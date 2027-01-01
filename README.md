# Codex-based-program

独立小程序合集。每个程序可以单独下载和使用，无需克隆整个仓库。点击程序名查看说明，或直接选择便携包或源码包。若进入文件页，点击 **Download raw file**。

| 程序 | 用途 | 阅读代码 | 独立下载 |
| --- | --- | --- | --- |
| [ChessLab · 棋格练习室](programs/chess-lab/) | 国际象棋对练、走法预演与棋格控制热力图 | [阅读指南](programs/chess-lab/source/) · [源码目录](programs/chess-lab/source/app/) | [Windows x64 便携包](programs/chess-lab/ChessLab-Windows-x64.zip?raw=true) · [源码包](programs/chess-lab/ChessLab-source.zip?raw=true) |

## 添加小程序

1. 在 `programs/` 下新建独立目录，例如 `programs/my-tool/`。
2. 将程序、资源及许可放在自己的目录或发布包内。每个程序独立管理依赖和版本，确保单独取出后仍能按说明运行。
3. 在该目录的 `README.md` 写明用途、环境、启动和退出步骤、主要文件、常见问题与验证方法。
4. 在 `source/` 展开可阅读的源码，附上从入口到核心逻辑的阅读指南。为本程序单独提供下载包，标明其中包含的依赖。
5. 在上表添加一行，检查说明和下载链接。

各程序的第三方组件及许可见对应说明和随包文件。
