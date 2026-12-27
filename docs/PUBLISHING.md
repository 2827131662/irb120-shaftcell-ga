# 发布到 GitHub 的操作说明

本项目已经是一个本地 Git 仓库（分支 `main`，有初始提交），但**没有配置远程地址，也没有推送到 github.com**：当前环境没有 GitHub 凭据，不能替用户创建或推送账号下的仓库。

## 方式一：在 GitHub 网页创建空仓库后推送

1. 在 GitHub 新建名为 `irb120-shaftcell-ga` 的空仓库（不要勾选 README/LICENSE，以免首次推送冲突）。
2. 在项目根目录执行：

```powershell
git remote add origin https://github.com/<你的用户名>/irb120-shaftcell-ga.git
git push -u origin main
```

3. 推送后 GitHub 会自动运行 `.github/workflows/ci.yml` 中的单元测试与几何校验。

## 方式二：直接上传仓库压缩包

交付包中的 `irb120-shaftcell-ga` 压缩包已包含 `.git`、README、LICENSE、源代码、结果、报告、PPT 与上游快照。解压后可以用 GitHub Desktop 的 **Add local repository** 打开，再 Publish repository。

## 不要提交的内容

`.gitignore` 已排除 `__pycache__/`、临时预览目录和中间文件。ABB 官方 PDF 只在正文中引用，不随项目再分发；正式仓库内保留了自行绘制的图、实验输出、报告与 PPT。
