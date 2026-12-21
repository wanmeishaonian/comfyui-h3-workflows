# ComfyUI 定版工作流 · Z-Image ERP + MiniMax H3 环绕视频

两个工作流，2026-12-21 在仙宫云 ComfyUI_v0.49.0 纯净版（RTX 4090D 24G）上从零部署并**实跑通过**。
节点、连线、参数与云机里实际安装的一致，导入即用。

| 工作流 | 文件 | 节点/连线 | 作用 |
|---|---|---|---|
| ① 高清参考图 | `workflows/01_高清参考图_ZImage_ERP.json` | 9 / 9 | Z-Image Turbo INT8 出 2048×1024 ERP（等距柱面）360° 母图 |
| ② 360 环绕视频 | `workflows/02_360环绕视频_H3_FL2VA.json` | 18 / 21 | 首/尾帧 → MiniMax H3 原生 FL2VA，出 1344×768 × 124 帧环绕视频 |

## 实测结果（2026-12-21，4090D 24G）

| 工作流 | 耗时 | 产出 | 备注 |
|---|---|---|---|
| ① | 446 s | `A0_zimage_erp_00001_.png` 2048×1024（2.53 MB） | 大部分时间花在首次加载 text encoder（CPU 端 5371 MB） |
| ② | 303 s | `B_orbit_360_local_h3_00001_.mp4` 1344×768 / 24 fps / 124 帧 / 5.167 s | 峰值显存 23,784 MB，24G 卡几乎打满 |

样例见 `samples/`，工作流图形预览见 `previews/`。

## 用法

1. 把两个 JSON 放进 ComfyUI 的 `user/default/workflows/`，刷新页面后在左侧「工作流」面板可见。
2. 先跑 ①，得到 ERP 母图（SaveImage 前缀 `A0_zimage_erp`）。
3. 把 ERP 用「等距柱面 → 透视」展开成两张 1344×768 的图（yaw 0° 作首帧、yaw 90° 作尾帧），命名为
   `A0_erp_persp_first.png` / `A0_erp_persp_last.png` 放进 `input/`；工作流 ② 的两个 LoadImage 就指向这两个名字。
4. 跑 ②，输出在 `output/video/B_orbit_360_local_h3_*.mp4`。

> ② 的两个 LoadImage 是固定文件名的：换成你自己的首尾帧时，要么改名覆盖，要么在节点里重新选图。

## 依赖模型

| 用途 | 模型 | 放置目录 | 大小 (B) |
|---|---|---|---|
| ① UNet | `z_image_turbo_int8_convrot.safetensors` | `models/diffusion_models` | 6,201,001,296 |
| ① 文本编码 | `qwen_3_4b_fp8_mixed.safetensors`（type=`qwen_image`, device=`cpu`） | `models/text_encoders` | 5,631,994,051 |
| ①② VAE | `ae.safetensors` | `models/vae` | 335,304,388 |
| ② UNet | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | `models/diffusion_models` | 20,970,379,616 |
| ② 文本编码 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`（type=`minimax`） | `models/text_encoders` | 15,687,142,551 |
| ② 视频 VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | `models/vae` | 2,811,065,184 |
| ② 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | `models/vae` | 605,254,808 |
| ② LoRA | `minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors` | `models/loras` | 366,647,000 |

下载源：

- ModelScope `Comfy-Org/z_image_turbo`（`split_files/diffusion_models`、`split_files/text_encoders`、`split_files/vae`）
- ModelScope `Comfy-Org/MiniMax-H3`（`diffusion_models`、`text_encoders`、`vae`）
- hf-mirror `Kijai/MiniMax-H3-experimental` → `loras/minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors`

## 踩过的坑

- **模型文件必须校验完整性，不能只看文件在不在**。LoRA 下到 89%（326,343,457 / 366,647,000）时 ComfyUI 只报 `safetensors file is corrupt/incomplete`。用 `curl -C -` 续传补齐即可；校验方法是读 safetensors 头部长度并与 `data_offsets` 推算的总长比对。
- **KSampler 的 widget 顺序在 0.49 前端里有 `control_after_generate` 一项**。老 JSON 的 6 值写法会被解析成 `cfg='euler'` 之类，报 `Failed to convert ... cfg`。①已按 7 值修正（`[seed, "fixed", steps, cfg, sampler, scheduler, denoise]`）。
- 纯净版 0.49.0 镜像已内置 H3 相关节点（TextEncodeZImageOmni / MiniMaxH3ImageToVideo / MiniMaxH3SigmaShift / VAEDecodeAudio 等），**不需要另装 VideoHelperSuite 或 H3 插件**。
- 无 systemd，ComfyUI 用 `screen` 起；改完模型或工作流后重启进程再跑，避免残留的坏模型缓存。

## 来源与版本

- 节点拓扑沿用 2026-12-13 的「原生版」批次（`v1.0-native-20261213`，坊间所称「一体化改造前」的那一版）。
- 2026-12-21 在新云机上重建环境、逐字节校验模型、两个工作流各自实跑通过。
- 「智能一体化 / 导演台 / FSS 30 秒 / 全功能合一」这些改造版**不在本仓库**。

## 关键参数速查

①  `KSampler: seed 12345, fixed, steps 9, cfg 1.0, euler, simple, denoise 1.0`；空 latent 2048×1024；SaveImage 前缀 `A0_zimage_erp`。

②  `RandomNoise: seed 20261214 / fixed`；`BasicScheduler: simple, steps 8, denoise 1.0`；`KSamplerSelect: euler`；`MiniMaxH3SigmaShift: 12 / 3`；`MiniMaxH3ImageToVideo: 1344×768, 124 帧, 24 fps`；LoRA 强度 1.0。
