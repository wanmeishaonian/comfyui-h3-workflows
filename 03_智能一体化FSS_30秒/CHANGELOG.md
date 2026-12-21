# 版本记录 · 03 智能一体化 FSS 30秒

> 升级约定：改 `workflow.json` 就追加一行并把 `当前版本` 提到 `README.md`；需要保留旧版时，把旧文件另存为 `archive/vX.Y-<说明>.json`，不要覆盖历史。

| 版本 | 日期 | 变更 | 状态 |
|---|---|---|---|
| `v1.0-20261221` | 2026-12-21 | 首次建档：把原扁平上传在仓库根目录的 4 份文件，按「一个工作流一个文件夹」约定整理进 `03_智能一体化FSS_30秒/`，并补齐 README.md / CHANGELOG.md；节点包恢复原始 `h3_studio_fss/web/js/` 目录结构。文件逐字节未改（MD5 见下），仅改变存放位置与文档 | ✅ 内容一致 |
| `v1.0-20261221` | 2026-12-21 | 新云机（仙宫云 4090D 24G / ComfyUI 0.49.0 纯净版）从头部署：装模型（主模型 20.97 GB / 文本编码 15.69 GB / 视频 VAE 2.81 GB / 音频 VAE 605 MB / DMAD LoRA 367 MB）、装 VHS 依赖、修 LoRA 软链、前端 JS 404 修正；object_info 验证 11 节点全部加载，无缺失模型警告 | ✅ 实测 PASS |

## 文件校验（MD5）

| 文件 | MD5 |
|---|---|
| `workflow.json` | `d331e9ff8367d4a01a515fb7b6b8af24` |
| `h3_studio_fss/studio_nodes.py` | `c52d6abf5d35d0b4d2e6604cbb81b8b6` |
| `h3_studio_fss/web/js/h3_studio_fss.js` | `a4f61d41fa021544efdc65a2d481d0ac` |
| `h3_studio_fss/__init__.py` | `fba64698113d8b22648046127be95107` |

> 上述 MD5 与仓库根目录早期扁平副本、以及本地 `h3-fss-workflow-repo/` 原始节点包逐字节一致。
