# AI Voice Agent with Advanced Latency & Interaction Metrics

## Project Overview
This project focused on developing a production-ready AI Voice Agent using the LiveKit ecosystem. The core objective was to move beyond simple "hello world" implementations to a system that provides human-like responsiveness, handles real-world interaction nuances (like interruptions), and provides deep visibility into performance metrics.

The agent is optimized for **low-latency**, **natural conversational flow**, and **hybrid interaction** (supporting both voice and text corrections during a live call).

---

## 🏗️ System Architecture & Process Steps

The project followed a modular architecture to ensure scalability and maintainability:

1.  **Environment Orchestration**: Developed a prewarming routine to handle Silero VAD loading at the worker level, resolving common Windows IPC stability issues.
2.  **Multimodal Interaction Hub**: Built a hybrid session handler that manages real-time audio streams alongside a text-input callback (`lk.chat`) for instant programmatic interruptions.
3.  **Metrics Engineering**:
    *   Implemented a custom `MetricsTracker` to listen to LiveKit's component-level metrics (STT, LLM, TTS).
    *   Developed a state-based latency calculator that marks user-speech-end (**T0**) and agent-start-speech (**T1**) to compute true End-to-End latency.
    *   Engineered barge-in detection logic by cross-referencing user and agent speaking states.
4.  **Signal Processing**: Integrated local silence detection and noise cancellation (BVCTelephony/BVC) to ensure clear input in various acoustic environments.

---

## 🧠 Brain & AI Models

| Layer | Provider/Model | Rationale |
| :--- | :--- | :--- |
| **STT** (Speech-to-Text) | **Deepgram Nova-3 Multi** | Optimized for low-latency transcribing and high accuracy in noise. |
| **LLM** (Large Language Model) | **OpenRouter (Claude-3 Haiku)** | Selected for the fastest "Time to First Token" and cost-effective high-speed reasoning. |
| **TTS** (Text-to-Speech) | **Cartesia Sonic-3** | Ultra-low latency voice generation (< 300ms TTFB). |
| **VAD** (Voice Activity Detection) | **Silero VAD** | Robust local detection to minimize unnecessary cloud STT calls. |

---

## 📈 Achieved Results

During a 500-second testing session with **34 turns** and **14 interruptions**, the agent demonstrated the following performance profile:

### Latency Metrics (Median)
*   **True E2E Performance**: **1,744ms** (from silence finish to voice start).
*   **LLM Thinking (TTFT)**: **1,007ms**.
*   **TTS Generation (TTFB)**: **274ms**.
*   **STT Sensitivity**: High precision tracking with **3.5s median audio duration** handled per turn.

### Interaction Quality
*   **Throughput**: Maintained **74.2 tokens per second** during sustained responses.
*   **Turn Recovery**: Successful context preservation after 100% of interruptions.
*   **Interruption Rate**: Averaged **1.68 interrupts per minute**, signifying natural back-and-forth flow.

---

## ⚙️ Project Setup & Execution

### 1. Environment Requirements
*   **Language**: Python 3.10+
*   **Platform**: Tested on Windows (with `IocpProactor` support).
*   **Backend**: LiveKit Cloud account and OpenRouter API key.

### 2. Quick Start
1.  **Install Dependencies**:
    ```bash
    pip install -r backend/requirements_agent.txt
    ```
2.  **Configure Secrets**:
    Create `backend/.env` (use `.env.example` as a template).
3.  **Run the Worker**:
    ```bash
    python backend/agent.py dev
    ```

### 3. File Structure
*   `backend/agent.py`: Main session handler and event orchestration.
*   `backend/metrics_tracker.py`: Dedicated statistical engine.
*   `backend/results.txt`: The latest production performance report.

---

## 🏁 Conclusion
This agent achieves a "human-like" feel through the combination of **Cartesia TTS** speed and accurate **VAD-based state tracking**. By measuring TRUE E2E latency instead of individual component times, the project provided actionable insights that led to a sub-2-second conversational delay, suitable for high-stakes voice interactions.
