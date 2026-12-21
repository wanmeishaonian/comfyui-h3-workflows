# 01 · 高清参考图 · Z-Image Turbo ERP

出 2048×1024 的 ERP（等距柱面）360° 母图，作为「360 环绕视频」的首尾帧来源。

| 项 | 值 |
|---|---|
| 当前版本 | `v1.0-native-20261213`（2026-12-21 实跑验证） |
| 文件 | `workflow.json`（8,189 B） |
| 节点 / 连线 | 9 / 9 |
| 输入 | 无（纯文生图） |
| 输出 | `output/A0_zimage_erp_*.png`，2048×1024 |
| 实测 | 446 s（4090D 24G，首次运行含模型加载） |

## 用法

放进 ComfyUI 的 `user/default/workflows/`，在左侧「工作流」面板打开即可跑。

## 参数

- `EmptyLatentImage`: 2048 × 1024，batch 1
- `KSampler`: seed **12345**、`control_after_generate` fixed、steps **9**、cfg **1.0**、sampler `euler`、scheduler `simple`、denoise 1.0
- `SaveImage` 前缀：`A0_zimage_erp`

## 依赖模型

| 用途 | 文件 | 目录 | 大小 (B) |
|---|---|---|---|
| UNet | `z_image_turbo_int8_convrot.safetensors` | `models/diffusion_models` | 6,201,001,296 |
| 文本编码 | `qwen_3_4b_fp8_mixed.safetensors`（type=`qwen_image`, device=`cpu`） | `models/text_encoders` | 5,631,994,051 |
| VAE | `ae.safetensors` | `models/vae` | 335,304,388 |

源：ModelScope `Comfy-Org/z_image_turbo`（`split_files/diffusion_models`、`split_files/text_encoders`、`split_files/vae`）。

## 本工作流专属注意

- **KSampler 的 widget 必须是 7 值**：`[seed, "fixed", steps, cfg, sampler, scheduler, denoise]`。老 JSON 的 6 值写法在 0.49 前端会被解析成 `cfg='euler'`，报 `Failed to convert ... cfg` / `Value not in list: scheduler`。本文件已修正。
- 跑得慢是正常的：首次主要在 CPU 上加载 5371 MB 的 text encoder，之后同一进程内再跑会快很多。
- 出图比例必须是 2:1（等距柱面），否则下游 `equi2persp` 展开会变形。
