# 02 · 360 环绕视频 · MiniMax H3 原生 FL2VA

首帧 + 尾帧 → 1344×768 / 24 fps / 124 帧（5.167 s）的 360° 环绕视频。

| 项 | 值 |
|---|---|
| 当前版本 | `v1.0-native-20261213`（2026-12-21 实跑验证） |
| 文件 | `workflow.json`（19,510 B） |
| 节点 / 连线 | 18 / 21 |
| 输入 | `input/A0_erp_persp_first.png`、`input/A0_erp_persp_last.png`（各 1344×768） |
| 输出 | `output/video/B_orbit_360_local_h3_*.mp4` |
| 实测 | 303 s（4090D 24G），峰值显存 **23,784 MB** |

## 首尾帧怎么来

用「01 高清参考图」出的 ERP 母图做等距柱面 → 透视展开，水平 FOV 90°：

- yaw **0°** → `A0_erp_persp_first.png`（首帧）
- yaw **90°** → `A0_erp_persp_last.png`（尾帧，闭环同视角）

两个 `LoadImage` 节点是**固定文件名**的。换素材要么同名覆盖，要么在节点里重新选图。

## 参数

- `RandomNoise`: seed **20261214**、fixed
- `BasicScheduler`: `simple`、steps **8**、denoise 1.0
- `KSamplerSelect`: `euler`；`SamplerCustomAdvanced`
- `MiniMaxH3SigmaShift`: **12 / 3**
- `MiniMaxH3ImageToVideo`: **1344 × 768**、**124** 帧、**24** fps
- LoRA `minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16`: 强度 **1.0**
- `SaveVideo` 前缀：`video/B_orbit_360_local_h3`

## 依赖模型

| 用途 | 文件 | 目录 | 大小 (B) |
|---|---|---|---|
| UNet | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | `models/diffusion_models` | 20,970,379,616 |
| 文本编码 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`（type=`minimax`） | `models/text_encoders` | 15,687,142,551 |
| 视频 VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | `models/vae` | 2,811,065,184 |
| 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | `models/vae` | 605,254,808 |
| LoRA | `minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors` | `models/loras` | 366,647,000 |
| VAE（与 01 共用） | `ae.safetensors` | `models/vae` | 335,304,388 |

源：ModelScope `Comfy-Org/MiniMax-H3`（`diffusion_models`、`text_encoders`、`vae`）；LoRA 在 hf-mirror `Kijai/MiniMax-H3-experimental` → `loras/`。

## 本工作流专属注意

- **LoRA 必须完整下载**。下到 89%（326,343,457 / 366,647,000）时 ComfyUI 只报 `safetensors file is corrupt/incomplete`，看不出是截断。用 `curl -C -` 续传补齐，并读 safetensors 头部长度与 `data_offsets` 推导总长来核验。
- **24G 显存几乎打满**（峰值 23.8 GB）。同卡上别同时挂别的任务；要稳定可以降帧数或降分辨率。
- 纯净版 0.49.0 镜像**已内置** H3 节点（`MiniMaxH3ImageToVideo`、`MiniMaxH3SigmaShift`、`VAEDecodeAudio` 等），不需要装 VideoHelperSuite 或第三方 H3 插件。
- 改过模型或工作流后，重启 ComfyUI 再跑，避免进程内残留坏模型缓存。
