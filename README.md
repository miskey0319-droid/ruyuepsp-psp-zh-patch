> 📮 **Telegram: [@miskey0319](https://t.me/miskey0319)** · GitHub: [@miskey0319-droid](https://github.com/miskey0319-droid)

# 如月真绫的指导 — PSP 移植版（ruyuepsp）修改补丁 · 第 13 版

给 PSP 移植版《如月真绫的指导》（Kirikiri SDL2 PSP / `ruyuepsp`）做的**性能优化 + PSP 实体按键适配 + bug 修复**。
作者：**小满 & miskey0319**

> 原版移植：lucky_krkr（Kirikiri SDL2 PSP）。本仓库只包含「修改补丁 + 打好补丁的 data.xp3」，不含原始 EBOOT 的源码。

---

## 内容

```
ruyuepsp-v13/
├── README.md
├── EBOOT.PBP                 ← 游戏本体（PSP 可执行文件）
├── data.xp3                  ← 修改版数据，第 13 版，375,409,935 字节
│                                md5 8cbc8445ed930e8b0218673f690a4d06
└── patch/                    ← 补丁源文件（玩游戏不需要，只是存档/可重现用）
    ├── script_psp_pad.ks          # 新增：PSP 按键 hook + 菜单 / 存档界面 / 对话框
    ├── script_ruyue_adapter.ks    # withback=false、rule 转场→crossfade
    ├── script_ruyue_stand.ks      # 立绘 tick 节流 30ms
    ├── script_first.ks / mode_saveload.ks / mode_title.ks / message.ks / customDialog.ks
    ├── system_MessageLayerADV.tjs # 关逐字淡入 + 逐字快速 drawText 路径
    ├── system_SharedContinuousHandler.tjs  # contfreq 240→60
    ├── system_MainWindow.tjs      # padKeyMap 接入 pspOnPad
    ├── rebuild.py / verify.py     # 重建与校验脚本（在 Termux + python3 下跑）
    ├── extra.txt / drop.txt       # 新增/删除的 xp3 条目清单（JPG 图片）
    └── tools/                     # 音频转码、PNG→JPG 转换脚本（ffmpeg + PIL）
```

## 使用方法

把 `ruyuepsp-v13` 整个文件夹拷到 PSP 的 `ms0:/PSP/GAME/` 下（或 PPSSPP 的 `PSP/GAME/`），直接开局即可。

（如果想改名，改成别的也行，只要文件夹里有 EBOOT.PBP + data.xp3 就行。）

**还原原版**：`data.xp3` 改回原始包（442,447,091 字节）即可，本仓库不包含原包。

## 修改内容

### 性能（流畅度）

| # | 改动 | 说明 |
|---|------|------|
| 1 | `MessageLayerADV.tjs` | 关闭逐字 400ms 淡入（`ch4Fade=false`）；新增逐字"快速路径"：默认左对齐/无阴影/无描边/无链接时直接 `drawText` 到消息层，跳过 **FadeChLayer 建层→光栅化→回贴→回收** 整条链（原版每个字都建一层） |
| 2 | `ruyue_adapter.ks` / `message.ks` | 消息层 `withback="false"`：每个字不再往背面消息层再画一遍（原来是双份渲染） |
| 3 | `SharedContinuousHandler.tjs` | `defaultcontfreq` 240 → 60（TJS 连续回调 4ms → 16ms） |
| 4 | `ruyue_stand.ks` | 立绘 tick 循环节流到 ~30ms |
| 5 | ~~音频全量转码~~ **（第12版已回滚）** | 第 10 版把 4485 个 OGG 转成了 22.05kHz 单声道（267MB → 155MB），结果 **PSP 上播放变调（升八度，声音像小黄人）** → 第 13 版已把全部 OGG 恢复为原始 44.1kHz 立体声（校验与原始逐字节一致）。音频优化放弃 |
| 6 | PNG → JPG（第 11 版） | `bgimage/bgimage_l/evimage/evimage_l` 里 418 个 480×272 不透明 PNG → JPG q90（81MB → 14MB）；3 个带真透明的 ev 图保留 PNG |
| 7 | 转场（第 11 版） | 5 处 rule 的 `universal` 转场（逐像素算 alpha）→ `crossfade`（代价：失去百叶窗/擦除效果） |

合计：`data.xp3` 445MB → **375MB**（图片 JPG 化省的）。

### PSP 实体按键

| 场景 | 按键 |
|------|------|
| 游戏中 | **START** 打开/关闭 PSP 菜单（存档/读档/快速存档/快速读档/自动/快进/隐藏对话框/重播语音）<br>**SELECT** 隐藏/显示对话框 · **L** 自动 · **R** 快进 · **×** 推进对话 |
| 标题画面 | **× / START** 开始 · **SELECT** 读档 |
| 存档/读档界面 | **↑↓** 选格 · **←→ / L R** 翻页 · **×** 确定 · **○** 返回 |
| 是/否对话框 | **×** 确定 · **○** 取消 |

> PSP 手柄在 SDL 映射表里没有 □/△ 的映射，引擎收不到。

### 修过的 bug

- 快速路径在消息层 `face=dfProvince` 时 `drawText` 抛 `Not drawble face type drawText` → 前后保存/恢复 `face`
- `global.pspMenuOpen` 与函数 `pspMenuOpen` 同名被覆盖 → 改名 `global.pspMenuOn`
- `pspMenuDraw` 的 `drawText` 包 try/catch（日志里出现过 `Font 'system_polyfill/font.ttf$s' cannot be used` 异常）
- 标题画面判定改用 `global.pspAtTitle`，修「游戏中按 × 有响声不推进」

## 更新记录

- **第 13 版（菜单防崩）**：pspMenuOpen 只有在菜单绘制成功后才置 `pspMenuOn=true`；`pspMenuDraw` 整段 try/catch（失败回滚标志）；`pspMenuMove` 失败即关闭菜单；`pspKeyHook` 外层 try/catch。修「按 START 呼不出菜单，之后按 ×/○/START 只响一声（sys013）」的卡死状态。

- **第 13 版（音频回滚）**：撤销 22.05kHz 单声道→升调如「小黄人」；恢复原始 44.1kHz 立体声 OGG。其余优化（逐字快速 drawText / withback=false / contfreq 60 / JPG 图片 / crossfade 转场 / PSP 按键）保留。

## 已知问题

- 菜单里「快速存档」在用户 PSP 上偶发闪退，尚无日志线索（`krkr.console.log` 在闪退前无异常记录）
- `bgm/*.ogg` 未转码（44.1k 立体声保留）：`.sli` 循环点按 44.1k 采样索引写的，改采样率需同步缩放
