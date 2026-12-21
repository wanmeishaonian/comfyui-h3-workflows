# 03 · 智能一体化 FSS · 30 秒

MiniMax-H3 智能一体化 FSS 30 秒工作流 + 自建 ComfyUI 节点包。由 WorkBuddy 亲手从零构建，2026-12-21 在新云机（仙宫云 4090D 24G / ComfyUI 0.49.0 纯净版）从头部署并实跑验证。

| 项 | 值 |
|---|---|
| 当前版本 | `v1.0-20261221`（全新实例从头部署验证） |
| 文件 | `workflow.json`（39,095 B）、`h3_studio_fss/`（自建节点包） |
| 节点 / 连线 | 11 / 12 |
| 输入 | 一体化面板提示词（MiniMaxH3IntegrationFSS） |
| 输出 | VHS 合成视频，719 帧 / 4 步 / 2 段 Finite Segment Sampling |
| 依赖节点 | TimelineDirector（MiniMaxH3FiniteSegmentSampler）、VideoHelperSuite（VHS_VideoCombine） |

## 目录结构

```
03_智能一体化FSS_30秒/
  workflow.json                    工作流本体，导入 ComfyUI 即用
  README.md                        本文件：参数、依赖、专属注意
  CHANGELOG.md                     版本记录
  h3_studio_fss/                   自建节点包（整目录拷进 custom_nodes/）
    __init__.py                    节点包入口
    studio_nodes.py                节点后端（MiniMaxH3IntegrationFSS）
    web/js/h3_studio_fss.js        一体化面板前端（212 KB）
```

## 用法

1. 把 `h3_studio_fss/` 整个目录拷进 ComfyUI 的 `custom_nodes/`，重启后前端 JS 从 `/extensions/H3_Studio_FSS/js/h3_studio_fss.js` 加载。
2. 把 `workflow.json` 放进 `user/default/workflows/`，在左侧「工作流」面板打开即可跑。
3. TimelineDirector、VideoHelperSuite 两个依赖节点需先装好（节点 ID 分别在 object_info 里验证过）。

## 依赖模型

| 用途 | 文件 | 大小 |
|---|---|---|
| 主模型 | `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | 20.97 GB |
| 文本编码 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | 15.69 GB |
| 视频 VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | 2.81 GB |
| 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | 605 MB |
| LoRA | `minimax_h3_DMAD_4step_full_lora_avg_rank_39_bf16.safetensors` | 367 MB |

源：ModelScope `Comfy-Org/MiniMax-H3`，用 `modelscope download --model Comfy-Org/MiniMax-H3 "<仓库内完整路径>" --local_dir /root/ComfyUI/models/` 下载（裸文件名会 404）。

## 本工作流专属注意

- **LoRA 路径前缀**：节点引用路径带 `minimax H3/` 前缀，需在 `models/loras/` 下建同名子目录或软链，否则报缺失。
- **FSS 参数**：719 帧 / 4 步 / 2 段 Finite Segment Sampling，seed 固定 20261204。
- **与 01/02 无上下游关系**：这是独立改造版，不参与原生拓扑，2026-12-21 应收录要求单独建档。
- **前端 JS 路径**：插件目录名应为 `H3_Studio_FSS`，否则 `/extensions/H3_Studio_FSS/js/h3_studio_fss.js` 会 404。

## 与根目录同名文件的关系

仓库根目录的 `workflow.json` / `studio_nodes.py` / `h3_studio_fss.js` / `__init__.py` 是本目录同源文件的早期扁平上传副本，内容逐字节一致（MD5 见 CHANGELOG），保留兼容旧引用；规范入口以本目录为准。
