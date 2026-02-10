import time
import statistics
import json
import math
from pathlib import Path
from collections import defaultdict
from typing import Dict, List


class MetricsTracker:
    """Track performance metrics for LiveKit voice agent."""

    def __init__(self):
        self.latencies: Dict[str, List[float]] = defaultdict(list)
        self.session_start_time = 0
        self.session_end_time = 0
        self.total_sessions = 0
        self.interruptions = 0
        self.user_turns = 0
        self.agent_is_speaking = False
        self.current_session_id = ""
        self.session_duration = 0

        # E2E manual tracking state
        self.last_user_speech_end = 0

    def start_session(self, session_id: str):
        self.current_session_id = session_id
        self.session_start_time = time.time()
        self.total_sessions += 1
        self.interruptions = 0
        self.user_turns = 0
        self.agent_is_speaking = False
        self.latencies.clear()
        self.last_user_speech_end = 0
        print(f"\n[METRICS] Session started: {session_id}")

    def record_user_turn(self):
        self.user_turns += 1

    def mark_user_speech_end(self):
        """T0: user finished speaking."""
        self.last_user_speech_end = time.time()
        self.record_user_turn()

    def record_speech_to_speech(self):
        """T1: agent started speaking. Compute E2E."""
        if self.last_user_speech_end > 0:
            latency = (time.time() - self.last_user_speech_end) * 1000
            self.latencies["speech_to_speech"].append(latency)
            self.last_user_speech_end = 0
            print(f"[METRICS] True E2E Latency: {latency:.2f}ms")

    def record_interruption(self):
        self.interruptions += 1
        print(f"[METRICS] Interruption detected (Total: {self.interruptions})")

    def update_session_duration(self, duration: float):
        self.session_duration = duration

    def end_session(self, duration: float):
        self.session_end_time = time.time()
        self.session_duration = duration
        self._save_metrics()
        print(f"[METRICS] Session ended. Duration: {duration:.2f}s")

    def get_stats(self, component: str):
        if component not in self.latencies or not self.latencies[component]:
            return {"median": 0, "p95": 0, "mean": 0}

        vals = list(self.latencies[component])
        vals_sorted = sorted(vals)
        
        def pctl(sorted_vals, p: float) -> float:
            if not sorted_vals:
                return 0.0
            k = math.ceil(p * len(sorted_vals)) - 1
            k = max(0, min(len(sorted_vals) - 1, k))
            return sorted_vals[k]

        median = statistics.median(vals_sorted)
        mean = statistics.mean(vals_sorted)
        p95 = pctl(vals_sorted, 0.95)
        
        return {"median": median, "p95": p95, "mean": mean}

    def record_metric_obj(self, m):
        """
        Accepts either:
        - MetricsCollectedEvent (with .metrics field)
        - Direct metrics objects emitted by STT/LLM/TTS plugins
        """
        metrics_obj = getattr(m, "metrics", m)

        # LLM metrics (duration, ttft, tokens/sec)
        if hasattr(metrics_obj, "ttft") or hasattr(metrics_obj, "total_tokens") or hasattr(metrics_obj, "tokens_per_second"):
            if hasattr(metrics_obj, "duration"):
                self.latencies["llm"].append(metrics_obj.duration * 1000)
            if hasattr(metrics_obj, "ttft"):
                self.latencies["llm_ttft"].append(metrics_obj.ttft * 1000)
            if hasattr(metrics_obj, "tokens_per_second"):
                self.latencies["llm_tps"].append(metrics_obj.tokens_per_second)
            return

        # TTS metrics (ttfb, duration, audio_duration, characters_count)
        if hasattr(metrics_obj, "ttfb") or hasattr(metrics_obj, "characters_count"):
            if hasattr(metrics_obj, "duration"):
                self.latencies["tts"].append(metrics_obj.duration * 1000)
            if hasattr(metrics_obj, "ttfb"):
                self.latencies["tts_ttfb"].append(metrics_obj.ttfb * 1000)
            return

        # STT metrics (duration, audio_duration)
        if hasattr(metrics_obj, "audio_duration") and hasattr(metrics_obj, "duration"):
            self.latencies["stt"].append(metrics_obj.duration * 1000)
            if hasattr(metrics_obj, "audio_duration"):
                self.latencies["stt_audio_duration"].append(metrics_obj.audio_duration * 1000)
            return

        # EOU metrics (end_of_utterance_delay, transcription_delay)
        if hasattr(metrics_obj, "end_of_utterance_delay") or hasattr(metrics_obj, "transcription_delay"):
            if hasattr(metrics_obj, "end_of_utterance_delay"):
                self.latencies["eou_delay"].append(metrics_obj.end_of_utterance_delay * 1000)
            if hasattr(metrics_obj, "transcription_delay"):
                self.latencies["eou_transcription_delay"].append(metrics_obj.transcription_delay * 1000)
            return

    def _save_metrics(self):
        log_entry = {
            "session_id": self.current_session_id,
            "timestamp": self.session_start_time,
            "duration": self.session_duration,
            "interruptions": self.interruptions,
            "latencies": dict(self.latencies),
        }

        log_path = Path("backend/metrics_log.json")
        log_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            logs = []
            if log_path.exists() and log_path.stat().st_size > 0:
                with open(log_path, "r", encoding="utf-8") as f:
                    try:
                        logs = json.load(f)
                    except json.JSONDecodeError:
                        logs = []
            logs.append(log_entry)
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump(logs, f, indent=2)
            print(f"[METRICS] Saved to {log_path.absolute()}")
        except Exception as e:
            print(f"[METRICS] Failed to save logs: {e}")

    def print_summary(self):
        print("\n" + "=" * 50)
        print("SESSION SUMMARY")
        print("=" * 50)

        print("\nPERFORMANCE METRICS")

        e2e = self.get_stats("speech_to_speech")
        if e2e["median"] > 0:
            print("\n1) TRUE E2E (Speech End -> Agent Audio Start)")
            print(f"   • Median: {e2e['median']:.2f}ms")
            print(f"   • P95:    {e2e['p95']:.2f}ms")
        else:
            print("\n1) TRUE E2E: No speech-to-speech turns recorded.")

        print("\n2) COMPONENT BREAKDOWN")
        for comp in ["stt", "stt_audio_duration", "llm", "llm_ttft", "tts", "tts_ttfb", "eou_delay", "eou_transcription_delay"]:
            if self.latencies.get(comp):
                stats = self.get_stats(comp)
                label = comp.replace("_", " ").upper()
                print(f"   • {label:<22} med={stats['median']:>8.2f}ms  p95={stats['p95']:>8.2f}ms")

        if self.latencies.get("llm_tps"):
            tps = self.get_stats("llm_tps")
            print(f"   • LLM TPS                 med={tps['median']:>8.2f} tok/s")

        print("\n3) INTERRUPTIONS & TURNS")
        print(f"   • User Turns:   {self.user_turns}")
        print(f"   • Interruptions: {self.interruptions}")
        if self.session_duration > 0:
            rate = self.interruptions / (self.session_duration / 60)
            print(f"   • Interruption Rate: {rate:.2f} / min")

        print("\n4) STABILITY")
        print(f"   • Duration: {self.session_duration:.2f}s")
        print("=" * 50 + "\n")
