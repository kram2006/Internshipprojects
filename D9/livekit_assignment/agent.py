import aiohttp
from dotenv import load_dotenv
import os
from pathlib import Path
import time
import asyncio

# Monkey patch aiohttp.ClientSession to ignore 'proxy' argument
_original_client_session_init = aiohttp.ClientSession.__init__

def _patched_client_session_init(self, *args, **kwargs):
    if "proxy" in kwargs:
        kwargs.pop("proxy")
    _original_client_session_init(self, *args, **kwargs)

aiohttp.ClientSession.__init__ = _patched_client_session_init

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io, JobProcess, JobContext
from livekit.plugins import openai, silero, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from metrics_tracker import MetricsTracker

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

metrics = MetricsTracker()

class VoiceAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a friendly and helpful AI voice assistant. "
                "You provide clear, concise responses without complex formatting. "
                "Keep responses natural and conversational."
            ),
        )

    async def on_enter(self):
        # Attach component metrics listeners as per official docs/recipes
        def metrics_wrapper(m):
            metrics.record_metric_obj(m)

        # Register listeners on specific components for clean recording
        self.session.stt.on("metrics_collected", metrics_wrapper)
        self.session.stt.on("eou_metrics_collected", metrics_wrapper)
        self.session.llm.on("metrics_collected", metrics_wrapper)
        self.session.tts.on("metrics_collected", metrics_wrapper)

        # Correct E2E marker: user speaking -> listening means "user stopped speaking"
        @self.session.on("user_state_changed")
        def on_user_state_changed(ev):
            print(f"[DEBUG] User state: {ev.old_state} -> {ev.new_state}")
            # If user starts speaking while agent is speaking, it's an interruption
            if ev.old_state == "listening" and ev.new_state == "speaking" and metrics.agent_is_speaking:
                metrics.record_interruption()
            
            # End of turn marker
            if ev.old_state == "speaking" and ev.new_state == "listening":
                metrics.mark_user_speech_end()

        # Agent state changes: record T1 when agent starts speaking
        @self.session.on("agent_state_changed")
        def on_agent_state_changed(ev):
            print(f"[DEBUG] Agent state: {ev.old_state} -> {ev.new_state}")
            metrics.agent_is_speaking = (ev.new_state == "speaking")
            if metrics.agent_is_speaking:
                metrics.record_speech_to_speech()

        # Debug transcription events
        @self.session.on("user_input_transcribed")
        def on_user_transcribed(ev):
            if ev.is_final:
                print(f"[USER] {ev.transcript}")

        # Optional: Generate initial greeting on entry
        self.session.generate_reply(
            instructions="Greet the user briefly in Indian English (e.g., 'Namaste! Hello!'). Be warm and helpful."
        )

server = AgentServer()

def prewarm(proc: JobProcess):
    """Pre-load VAD model once per worker process to reduce connection latency and stabilize IPC."""
    print("[DEBUG] Prewarming worker process (loading VAD)...")
    proc.userdata["vad"] = silero.VAD.load()

server.setup_fnc = prewarm

def text_input_handler(session: AgentSession, event: room_io.TextInputEvent) -> None:
    """Handle typed chat messages for corrections or secondary input."""
    msg = event.text.strip()
    if msg:
        print(f"[CHAT] Received text input: {msg}")
        # Only count as interruption if agent is talking
        if metrics.agent_is_speaking:
            metrics.record_interruption()
        # Interrupt the agent and process the text as user input
        session.interrupt()
        # Generate the reply directly (returns SpeechHandle)
        session.generate_reply(user_input=msg)

@server.rtc_session()
async def voice_agent_session(ctx: JobContext):
    """Main agent session handler."""
    
    # Record session start
    session_start = time.time()
    metrics.start_session(ctx.room.name)
    
    # Get OpenRouter model from environment or use default
    openrouter_model = os.getenv("OPENROUTER_MODEL", "openai/gpt-3.5-turbo")
    
    # Create session with OpenRouter LLM
    session = AgentSession(
        # Use OpenRouter with fallback models for reliability
        llm=openai.LLM.with_openrouter(
            model=openrouter_model,
            fallback_models=[
                "openai/gpt-3.5-turbo",
                "openai/gpt-4o-mini",
            ],
        ),
        # STT via LiveKit Inference
        stt="deepgram/nova-3:multi",
        # TTS via LiveKit Inference
        tts="cartesia/sonic-3:3b554273-4299-48b9-9aaf-eefd438e3941",
        # Use pre-loaded Voice Activity Detection from worker process
        vad=ctx.proc.userdata["vad"],
        # Turn detection for natural conversation flow
        turn_detection=MultilingualModel(),
    )
    
    # Start the session
    await session.start(
        room=ctx.room,
        agent=VoiceAssistant(),
        room_options=room_io.RoomOptions(
            text_input=room_io.TextInputOptions(text_input_cb=text_input_handler),
            audio_input=room_io.AudioInputOptions(
                # Enhanced noise cancellation
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony() 
                    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP 
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )
    
    # Crucial: Connect the job context to the room to enable event flow
    await ctx.connect()
    
    # Track conversation duration in background
    async def track_conversation_metrics():
        conversation_duration = 0
        while True:
            await asyncio.sleep(10)
            conversation_duration += 10
            metrics.update_session_duration(conversation_duration)
    
    metrics_task = asyncio.create_task(track_conversation_metrics())
    
    # Wait for user disconnect
    while ctx.room.connection_state == rtc.ConnectionState.CONN_CONNECTED:
        if len(ctx.room.remote_participants) == 0:
            print("[AGENT] User disconnected, ending session...")
            break
        await asyncio.sleep(1)
    
    metrics_task.cancel()
    
    # Record final metrics
    total_duration = time.time() - session_start
    metrics.end_session(total_duration)
    metrics.print_summary()

if __name__ == "__main__":
    agents.cli.run_app(server)
