# ComfyUI and MiniMax H3

## Green MI25 launcher

Open http://127.0.0.1:8188 when the service is running. After logout or reboot, start it with

```bash
systemd-run --user --unit=comfy-mi25 --collect /srv/host/apps/rea/ComfyUI/start-mi25
```

Check startup with `journalctl --user -u comfy-mi25 -n 20`. Stop with `systemctl --user stop comfy-mi25`. Only run one launcher on port 8188.

This profile selects Green (ROCr 0, PCI 06 on this boot), low VRAM mode and CPU VAE. It uses the existing phase4 torch-eager gfx900 build of PyTorch 2.12 with ROCm 10.1, the .rocm companion libraries and .venv for ComfyUI dependencies. Keep all three directories. TorchVision and TorchAudio are CPU builds. Both cards passed small FP16 matrix tests. ComfyUI created and saved a five-frame empty H3 latent. This test does not load any weights or produce video.

Before a full render, finish the H3 download, stop Qwen from Astra's Inference tab to release VRAM and restart ComfyUI to refresh the file lists. Monitor the cards in Astra. Full model execution and memory fit remain unverified.

## CPU fallback

Start with `/srv/host/apps/rea/ComfyUI/start-comfyui` in a terminal. Open http://127.0.0.1:8188 in a browser. Stop the server with Ctrl+C in that terminal. Outputs are saved in `ComfyUI/output`.

The fallback launcher uses CPU-only PyTorch. The installed setup does not use either MI25 and H3 inference has not been validated. H3 is very large and this 35 GiB system may run out of memory or take an impractical amount of time. Qwen also consumes resources while running.

Once model files are present and a compatible backend is established, open Workflow > Browse Templates and choose MiniMax H3 T2V, or load `user/default/workflows/MiniMax-H3-T2V.json`. Enter a prompt, choose a short duration and small resolution, then queue the workflow. Image-to-video templates accept an input image. See https://docs.comfy.org/tutorials/video/minimax/minimax-h3-native for model selection and detailed workflows.

The files are from https://huggingface.co/Comfy-Org/MiniMax-H3. Review https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE. The community agreement contains territory restrictions, including the United States, and provides a separate licensing route. Determine your eligibility before use.

The existing VegaRevive GPU power and cooling safeguards were designed for the Qwen service and are not integrated with ComfyUI. Do not treat them as guarding a ComfyUI GPU workload. Check cooling and implement monitoring before attempting a GPU backend.

The current model download runs as `vegarevive-h3-download.service`. Check it with `systemctl --user status vegarevive-h3-download` and its log with `journalctl --user -u vegarevive-h3-download`. If interrupted, run `systemctl --user start --no-block vegarevive-h3-download` to resume. The workflow cannot run until downloads complete and compatibility is resolved. End-to-end H3 generation remains untested.
The service resumes on login until all five files including the eight-step LoRA pass SHA-256 verification. Incomplete downloads use .part filenames. See h3-files.json for sizes and hashes.

## Episode shots

Open H3-Preview-5s in Workflows first. The draft presets use 0.2 MP widescreen, eight-step Turbo and 24 fps. Replace the sample prompt. H3-Draft-14s targets 345 frames (14.375 seconds). H3-Draft-15s targets 362 frames (15.083 seconds). Trim the last two frames and matching audio for an exact 15 seconds. Verify actual output timing in your editor.

To prepare multiple shots, copy episode-tools/shots.csv, give each row a unique shot name such as E01-S010, and edit its prompt, duration and seed. From the ComfyUI directory run python3 episode-tools/shots.py your-copy.csv. Existing filenames are protected. Open the generated H3 files in ComfyUI and queue each once. Renders go to output/video/Episode01. A seed alone does not maintain character identity. Use the first_frame input for a reference still or the previous shot's final frame for a continuous action. These presets have not been render-tested.
