# GitHub 在线仓库与后续更新

本项目已发布到：

<https://github.com/2827131662/irb120-shaftcell-ga>

- 默认分支：`main`
- GitHub Actions 的 `tests` 工作流已运行成功（12 项单元测试 + 几何校核）
- 仓库包含代码、测试、结果数据、报告、PPT、运行配置、许可证和 MIT 上游快照

## 本地仓库

本地 `.git` 的 `main` 与 GitHub 的 `main` 对齐，`origin` 指向上面的公开仓库，且不含任何令牌。

原来的本地提交历史保留为标签 `local-before-github-sync`，不会丢失。

## 在 PyCharm 中查看与更新

1. 用桌面的 **IRB120轴系装配作业 - PyCharm** 快捷方式打开项目。
2. 右上角选择共享配置 `0 · 一键运行全部（几何校核 + GA）`，点击绿色运行按钮。
3. 如要提交新修改：**Git → Commit**，然后 **Git → Push**。PyCharm 会在首次推送时要求登录 GitHub，按界面跳转浏览器授权即可；不要把令牌写进项目文件或 README。
4. `PyCharm → Settings → Git` 里的 Git 可执行文件如果为空，选择 `C:\Program Files\Git\cmd\git.exe`（若已安装）；未安装 Git 不影响运行 Python 项目。

## 不要提交的内容

- `.idea/` 是个人 IDE 配置；`.gitignore` 已排除。
- `.venv/`、`__pycache__/` 等运行缓存不入库。
- `github_token.txt` 或任何访问令牌不要复制进仓库。

ABB 官方 PDF 只在正文引用，不随项目再分发；正式仓库内为自行绘制的图、实验输出、报告与 PPT。
