# Plan: Evaluating MiniCPM-o 4.5 for a Real-Time Conversational Avatar

**Goal:** Decide whether MiniCPM-o 4.5 fits a real-time avatar that can see the user, and give a clear go / no-go / go-with-conditions recommendation.

**Constraint:** No dedicated GPU. Quality is tested directly. Latency and scale are measured on available hardware and projected to production, and are labeled as estimates.

**Compute options**
- **Free cloud GPUs:** Google Colab or Kaggle (T4, 16GB) running the int4 build (~11GB) for scripted batch tests.
- **Apple Silicon Mac (if available):** llama.cpp-omni for local half/full-duplex runs and the WebRTC demo.
- **Official online demo:** hands-on qualitative testing.
- **CPU-only GGUF:** offline answer-quality checks only (too slow for real-time).

---

## Phase 0: Scope and Requirements

**Steps**
1. List what the avatar needs: low latency, natural turn-taking, visual grounding, speech quality, integration fit (lip-sync, persona, guardrails), cost/scale, licensing.
2. Define a measurable metric and pass threshold for each. Mark latency and throughput as **estimated** metrics.
3. Pick a baseline that needs no GPU: a hosted realtime API (OpenAI Realtime / Gemini Live) or a cascaded API pipeline (ASR → LLM → TTS).
4. State assumptions: language, deployment, and that testing uses a quantized model on consumer/free hardware.

**Deliverable:** Requirements and metrics table (measured vs. estimated metrics marked).

---

## Phase 1: Desk Research

**Steps**
1. Read the paper, focusing on the duplex mechanism, speak/listen decisions, video sampling and limitations.
2. Review the model card and repo: architecture, hardware needs, languages, license, demos.
3. Record the published efficiency numbers (time to first token, decoding speed, memory for bf16 vs. int4) as anchors for projections.
4. List the gaps between published claims and the avatar's needs.

**Deliverable:** Short "claims vs. what to verify" summary, plus the reference numbers used for projections.

---

## Phase 2: Environment Setup

**Steps**
1. Set up the int4/GGUF build on Colab/Kaggle, and llama.cpp-omni on a Mac if available.
2. Try the official online demo for first impressions.
3. Run the duplex/streaming inference from scripts or notebooks.
4. Record hardware specs for every run, and log setup issues.

**Deliverable:** Reproducible notebook/scripts and README, including instructions to run on a real GPU.

---

## Phase 3: Test Harness

**Steps**
1. Record a test-clip set: Q&A, visual questions, scene changes, interruptions, pauses, noisy and low-light conditions.
2. Build two modes on the same code:
   - **Offline quality mode:** feeds clips without real-time pacing and scores the outputs. Runs on any hardware.
   - **Latency mode:** feeds clips in real time, timestamps events, and tags results with the hardware used. Rerunnable with one command on a production GPU.
3. Log all outputs to JSON.
4. Run the same clips through the hosted baseline.

**Deliverable:** Harness code (both modes) and test-clip dataset (or manifest).

---

## Phase 4: Evaluation

**Steps**
1. **Latency (measured + projected):** measure on available hardware, broken down by component (encoding, speak decision, first audio). Project production latency from the published numbers, and label it as a projection.
2. **Turn-taking:** barge-in, false interruptions, backchannels (scripted clips plus the online demo).
3. **Visual grounding:** accuracy, hallucination rate, scene-change awareness.
4. **Speech quality:** naturalness, voice consistency, voice cloning.
5. **Conversation quality:** relevance, persona adherence, long-session coherence.
6. **Robustness:** noise, lighting, accents.
7. **Quantization check:** spot-check int4 outputs against the online demo to see whether quantization hurt quality.
8. **Throughput and cost (estimated):** derive concurrency and $/session-hour from memory footprint and public GPU pricing instead of a load test.
9. **Integration fit:** lip-sync timing, tools/RAG, safety controls.
10. **Baseline:** run the same tests against the hosted API.

**Deliverable:** Results folder with raw logs, summary CSV and charts; measured and estimated values clearly separated.

---

## Phase 5: Demo

**Steps**
1. Build a minimal avatar prototype: input → model → audio → simple animated face.
   - With a Mac: live webcam + mic through llama.cpp-omni / the WebRTC demo.
   - Without one: run the prototype on pre-recorded clips, plus a screen recording of the online demo.
2. Record a short video showing both successes and failures.

**Deliverable:** Demo code and recorded video.

---

## Phase 6: Analysis and Recommendation

**Steps**
1. Score each requirement pass / partial / fail, noting which are measured and which are projected.
2. Make a conditional recommendation: a quality verdict now, plus the latency/cost thresholds on target hardware that would confirm or flip it.
3. Outline alternatives, mitigations, risks and next steps, starting with running the latency harness on a production GPU.

**Deliverable:** Scored requirements table and conditional recommendation.

---

## Phase 7: Report and Packaging

**Steps**
1. Write the report: TL;DR, requirements, method, results, failures, cost, recommendation.
2. Add a clear limitations section: quantized model, no production GPU, projected latency and throughput.
3. Organize the repo and confirm it reproduces end to end, including a one-command GPU rerun.

**Deliverable:** Final report and repository:

```
minicpm-o-avatar-eval/
├── README.md        # incl. how to rerun on a GPU
├── REPORT.md
├── setup/           # notebooks, scripts
├── harness/         # offline quality + latency modes
├── baseline/        # hosted API comparison
├── clips/
├── results/         # measured vs. estimated
└── demo/
```
