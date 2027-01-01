# ChessLab 源码阅读指南

[程序主页](../README.md) · [浏览代码](app/) · [下载源码 ZIP](../ChessLab-source.zip?raw=true)

先从一手白棋入手。白兵从 e2 走到 e4，程序用字符串 `e2e4` 表示这步棋。锁定预演时，你能看到黑方可能怎么走。点击确认后，黑方才真正落子。

## 跟踪一次走子

| 步骤 | 从这里读 | 重点观察 |
| --- | --- | --- |
| 1. 选择目标格 | [index.html · click / select](app/index.html#L130-L155) | `pick` 保存候选走法，`history` 保存已确认的棋步。 |
| 2. 预览黑方 | [index.html · forecastOdds](app/index.html#L104-L119) | 将候选步临时追加到历史，发送 `preview: true`。切换候选时用请求编号丢弃过期结果。 |
| 3. 重建棋盘 | [play.py · state](app/play.py#L9-L28) | 每次请求从初始局面逐步回放，交给 [chess](app/chess/__init__.py) 校验走法。预览只返回概率最高的至多三步。 |
| 4. 确认落子 | [index.html · load](app/index.html#L121-L129) → [opponent.py · distribution](app/opponent.py#L62) | `ai: true` 时从筛选后的完整概率分布抽样，把黑方应手写入本次返回的棋谱。 |
| 5. 更新界面 | [coach.py · snapshot](app/coach.py#L29) → [review](app/coach.py#L87) → [index.html · draw](app/index.html#L216) | `now` 描述当前局面，`hints` 按走法组织教学预演，`best` 标记推荐走法。 |

## 为什么预览和实战可能不同？

[防守筛选](app/opponent.py#L49-L60) 先逐步检查每个合法应手可能造成的危险，保留最高安全等级。随后按难度限制候选与最高分的差距，再结合温度和风格调整概率。[sample_move](app/opponent.py) 按概率抽样。前三项概率相加可以小于 100%，排在第四或更后的走法也可能被选中。

在默认进阶、均衡设置下，用随包参数测试 `e2e4` 后的局面，预览前三项为 `e7e6`（12.19%）、`e7e5`（10.86%）、`c7c5`（10.80%）。一次实际抽样选中了 `g8h6`。可以在 `app` 目录运行以下命令自行观察，第二行输出可能变化。

```powershell
python -c "import play; print(play.state(dict(history=['e2e4'], preview=True))); print(play.state(dict(history=['e2e4'], ai=True))['history'])"
```

## 棋格、评分与战术

- **热力图**　[reach.py · influence](app/reach.py#L46) 分别计算双方控制力。每个棋子当前控制的格子计 1，一步、两步新增的格子分别计 0.4 和 0.16。例如某格由一枚白子直接控制、另一枚白子一步可控，白方合计 1.4。未来控制描述同一棋子的活动潜力，未模拟对方在中间的反击。
- **局面评分**　[lab.py · features](app/lab.py#L27) 从刚走完棋的一方看局面，提取子力、中心控制、受威胁子力和王的安全等 11 项特征。[scores](app/lab.py#L62-L66) 在模型模式下按顺序与 [weights.json](app/weights.json) 做点积。简单档使用 [Sunfish](app/sunfish.py) 的子力位置表增量，困难档还会检查战术反击。
- **战术判断**　[tactics.py](app/tactics.py) 处理吃子、回吃与杀棋威胁。[forcing.py](app/forcing.py) 在限定深度和节点数内搜索强制杀，防守方只需找到一个有效应手即可推翻该进攻路线。搜索耗尽预算时无法证明必杀。

## 从源码运行

源码包保留原便携包中除 `app/runtime/` 外的全部文件。原版 [play.cmd](play.cmd) 和 [使用说明](使用说明.txt) 适用于带运行环境的便携包。单独下载源码后，在本文件所在目录打开 PowerShell，使用已安装的 Python 3.12 执行以下命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy==2.1.3
Set-Location app
..\.venv\Scripts\python.exe -X utf8 play.py
```

[服务入口](app/play.py#L30) 在本机随机端口提供棋盘和 `POST /play`。请在 `app` 目录启动，程序通过相对路径读取参数和页面。浏览器打开后走 e2 → e4，确认黑方应答并刷新棋盘。按 Ctrl+C 停止服务。

若使用便携包，可在解压后的 `app` 目录用 `.\runtime\python.exe` 代替示例中的 `python`。第三方许可见 [LICENSE.txt](app/LICENSE.txt) 和 [LICENSE.md](app/LICENSE.md)。

