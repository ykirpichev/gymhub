"""Qwen4 (Qwen/Qwen4-35B-A3B, Apache-2.0, open weights) behind vLLM's OpenAI-compatible server on Modal.

On demand only: nothing is scheduled, no container is kept warm (min_containers=0) and an idle container
stops after SCALEDOWN seconds. Two ways to run it:

  * The tutor eval (examples/tutor-eval/run.py --qwen) runs this app ephemerally: it starts with the
    eval, is stopped when the eval ends, and the API key is random for that run.
  * For a board (staging first): `modal deploy deploy/modal/qwen_vllm.py` after
    `modal secret create gymhub-qwen-key VLLM_API_KEY=<key>`; store the same key with
    `deploy/gcp.sh ai-key qwen`, and add the URL to GYMHUB_LLM_PROVIDERS (docs in gymhub/llm.py).
    The first request after an idle spell waits for a cold start (weights are cached on a Volume).

Weights: the FP8 checkpoint is ~40 GB in GPU memory, so one H100 80GB fits it with a 32k context.
QWEN_GPU picks another GPU (B200 also enables the NVFP4 KV cache the vLLM recipe uses).
"""

import os
import subprocess

import modal

MODEL = os.environ.get("QWEN_MODEL", "Qwen/Qwen4-35B-A3B-FP8")
GPU = os.environ.get("QWEN_GPU", "H100")
IMAGE = os.environ.get("QWEN_VLLM_IMAGE", "vllm/vllm-openai:qwen4")  # vLLM >= 0.36 (recipes.vllm.ai/Qwen/Qwen4-35B-A3B)
SECRET = os.environ.get("QWEN_SECRET", "gymhub-qwen-key")  # holds VLLM_API_KEY; the eval passes its own
SCALEDOWN = int(os.environ.get("QWEN_SCALEDOWN", "120"))
PORT = 8000
MINUTES = 60

# The vLLM image's own Python is not on Modal's path; add one for Modal's runtime. `vllm` keeps its own interpreter.
image = (modal.Image.from_registry(IMAGE, add_python="3.12").entrypoint([])
         .env({"HF_XET_HIGH_PERFORMANCE": "1", "QWEN_MODEL": MODEL, "QWEN_GPU": GPU}))
weights = modal.Volume.from_name("gymhub-hf-cache", create_if_missing=True)
compile_cache = modal.Volume.from_name("gymhub-vllm-cache", create_if_missing=True)
app = modal.App(os.environ.get("QWEN_APP", "gymhub-qwen4"))  # the eval runs as gymhub-qwen4-eval


def _secret():
    key = os.environ.get("QWEN_EPHEMERAL_KEY")
    return modal.Secret.from_dict({"VLLM_API_KEY": key}) if key else modal.Secret.from_name(SECRET)


@app.function(image=image, gpu=GPU, secrets=[_secret()], timeout=30 * MINUTES, scaledown_window=SCALEDOWN,
              min_containers=0, max_containers=1,
              volumes={"/root/.cache/huggingface": weights, "/root/.cache/vllm": compile_cache})
@modal.concurrent(max_inputs=16)
@modal.web_server(port=PORT, startup_timeout=20 * MINUTES)
def serve():
    blackwell = GPU.upper().startswith(("B200", "B300", "GB"))
    cmd = ["vllm", "serve", MODEL, "--served-model-name", MODEL, "--host", "0.0.0.0", "--port", str(PORT),
           "--trust-remote-code", "--enable-prefix-caching", "--max-model-len", "32768",
           "--gpu-memory-utilization", "0.90", "--reasoning-parser", "qwen4",
           "--kv-cache-dtype", "nvfp4" if blackwell else "fp8",
           "--speculative-config", '{"method":"mtp","num_speculative_tokens":3}']
    # vLLM reads VLLM_API_KEY itself and then requires "Authorization: Bearer <key>" on /v1.
    subprocess.Popen(cmd)
