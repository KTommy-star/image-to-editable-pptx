# image-to-editable-pptx 项目主页

静态站，部署在 GitHub Pages：<https://ktommy-star.github.io/image-to-editable-pptx/>

## 形态

- 主页保留内嵌样式与交互，插画从同源 art/ 目录按主题和视口加载。
- `og-cover.png` — 1280 × 640 社交分享卡（`og:image` / `twitter:image`），由深色 hero 居中放在深色页面底上导出。
- `src/` — 构建源：`style.css`、`body.html`、`app.js`、`build_site.py`、`make_og.py`（不随站点发布）。

## 页面内容

| 区块 | 内容 |
| --- | --- |
| 顶栏 | 品牌标（可编辑文本框 + 四角手柄的原创小图标）、页内导航、动效开关、主题切换（自动 / 浅色 / 深色）、GitHub 入口 |
| Hero | README 同款 hero（浅 / 深成对）+ H1 + 一句话 + 3 个按钮 + 3 个关键数字（3 类可编辑对象 / 3 阶段 / 0 整页截图） |
| `01` 问题 | 3 张痛点 → 做法卡 + 「默认交付 PPTX 就结束」提示 + 3 个常见后续需求 |
| `02` 范围 | scope 插画 + 适用 / 不适用两份清单 |
| `03` 快速开始 | 5 张步骤卡（建视觉清单 / 测量 / 抠素材 / 写构建脚本 / 渲染验收），内含 4 段可复制代码与沙箱提示 |
| `04` 你会得到什么 | output 插画 + 交付物清单 + verify.py 示例输出终端 + 4 个对象统计（24 / 27 / 4 / 8） |
| `05` 九条铁律 | SKILL.md 的 9 条硬规则卡片 |
| `06` 完整流程 | pipeline 插画 + 3 张阶段卡 + 「以下可选」分隔 + 3 张虚线可选卡 + 副作用提示 |
| `07` 安装与环境 | 安装代码卡、环境卡、三种用法分段切换、macOS / Windows / Linux 分段切换、非标准环境片段 |
| `08` 常见问题 | 8 条 `<details>` 折叠问答 |
| `09` 可选扩展 | extras 插画 + 6 张扩展卡（字号标定 / 导出 PDF / 一键流程 / 拆分复合图 / 诊断扎堆 / 插入 LaTeX），均带「明确要求」标记 |
| `10` 目录结构与参与 | 目录树（SKILL.md / 5 references / 16 scripts / examples）+ 参与说明 + 改进方向表 |
| 页脚 | Tomphie 字标、链接与许可说明 |

## 交互与无障碍

- 主题：`自动 → 浅色 → 深色` 循环，写入 `localStorage['i2e-theme']`；无 JS 时按 `prefers-color-scheme` 显示，浅深插画由 `.only-light` / `.only-dark` 切换。
- 动效：2px 顶部滚动进度线、卡片错峰 reveal（10px / 0.5s）、hover 轻抬、导航 scrollspy；顶栏「动效」按钮可暂停，`prefers-reduced-motion: reduce` 全静态且内容可见。
- 三种用法与三平台安装用 `aria-pressed` 分段切换；无 JS 时两组面板全部展开（`[hidden]` 由 JS 控制）。
- 菜单锚点 `scroll-margin-top: 92px` 不被 64 px 粘性顶栏遮挡；`skip link`、`aria-pressed`、键盘可达的关注样式；FAQ 使用原生 `<details>`。
- 390 px 真视口 `scrollWidth = 390`，无横向溢出；打印隐藏顶栏、按钮并展开 FAQ。

## 浏览器工具

[在线使用](https://ktommy-star.github.io/image-to-editable-pptx/tool/)

在线版逐页识别中英文和简单几何，按需加载 Tesseract.js 与语言包。请在重建预览中修正误识别、裁选素材并确认目标设备字体。导出仅包含重建对象，单个素材不得超过画布面积的 55%。

文件在浏览器中处理。页面和运行依赖由本站提供。工具源码在 `tool/`，构建脚本按锁文件生成 `tool/vendor/` 和组件许可。建议用 Node.js 24，从仓库根目录运行。

## 构建

```bash
npm ci --prefix site/src --ignore-scripts
npm run build --prefix site/src
node --test site/src/tool.test.mjs
python3 site/src/build_site.py            # 写入 site/index.html
python3 site/src/build_site.py --check    # 校验产物与源一致
python3 site/src/make_og.py               # 重新导出 site/og-cover.png（需 rsvg-convert）
```

构建脚本从项目的原始素材生成同源插画和主页。请在修改页面源文件后重新生成。

## 部署

`.github/workflows/pages.yml` 在 `site/**` 变更时把 `site/`（去掉 `src/` 与 `README.md`）推到 `gh-pages` 分支；GitHub Pages 以该分支根目录发布。
