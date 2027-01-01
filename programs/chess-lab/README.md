# ChessLab · 棋格练习室

[返回程序列表](../../README.md) · [源码阅读指南](source/) · [浏览全部程序代码](source/app/)

在浏览器中执白练习国际象棋。可在落子前比较候选走法，用教练提示和热力图查看攻防变化，也可关闭辅助自行判断。

## 单独下载 ChessLab

| 用途 | 下载 | 运行条件 |
| --- | --- | --- |
| 直接下棋 | [Windows x64 便携包 · 21.4 MiB](ChessLab-Windows-x64.zip?raw=true) | 完整解压后双击 `play.cmd`，已含运行环境 |
| 阅读或修改代码 | [源码 ZIP](ChessLab-source.zip?raw=true) | 自备 Python 3.12 和 NumPy 2.1.3，按[源码指南](source/)运行 |

两个下载包都只包含 ChessLab。若链接打开文件预览页，点击 **Download raw file**。想在线了解程序，可以从 [白兵走 e4 的完整流程](source/) 开始。

## 开始一局

1. 在 Windows 10/11 x64 上下载 ZIP，右键选择“全部解压”。保留 `play.cmd` 与 `app` 文件夹的相对位置。
2. 双击 `play.cmd`，保持命令窗口开启。程序会启动仅监听本机的服务并打开浏览器。可离线使用，无需另装 Python、NumPy 或 Node.js。
3. 选中白子，悬停预览走法，点击目标格锁定预演，确认后落子。热力图用蓝红显示双方控制力差异。“单子推演”可查看当前及未来一至两步的控制格。
4. 结束时关闭棋盘页面和命令窗口。只关闭网页会保留本机服务。

若浏览器没有自动打开，复制命令窗口中以 `http://127.0.0.1:` 开头的完整网址。每次启动端口可能不同。直接打开 `index.html` 无法启动对局服务。若提示缺少 Python，请重新完整解压。

## 包内文件

| 路径 | 作用 |
| --- | --- |
| `play.cmd`、`使用说明.txt` | Windows 启动入口和快速指南 |
| `app/play.py`、`app/index.html` | 本机 HTTP 服务和棋盘界面 |
| `app/lab.py`、`app/weights.json` | 局面评估和模型参数 |
| `app/coach.py`、`app/reach.py` | 走法提示和棋格控制推演 |
| `app/opponent.py`、`app/tactics.py`、`app/forcing.py` | 对手选招、回吃判断与强制杀搜索 |
| `app/chess/`、`app/sunfish.py` | 棋规和评估所用的第三方代码 |
| `app/runtime/` | Python 3.12.10 和 NumPy 2.1.3 运行环境 |

第三方许可见 `app/LICENSE.txt`、`app/LICENSE.md`、`app/runtime/LICENSE.txt` 和 `app/runtime/numpy-2.1.3.dist-info/LICENSE.txt`。

## 验证下载

在下载目录运行 PowerShell 命令，核对所下载文件的 SHA-256。

```powershell
Get-FileHash .\ChessLab-*.zip -Algorithm SHA256
```

便携包 `C754C006BFE8F898847CB62906D8E1C1150E54EE511B3A23D959789BC8B7BFAA`

源码包 `5FA15857F08D7C3D782EE73C63A06DD4D2071DCEEEB7935B9A949CDB28E5C501`

功能自检可从初始局面将白兵从 e2 走到 e4，确认后检查黑方是否应答、棋盘和热力图是否更新。
