# Sequoia-X 选股桌面版

把原来的命令行选股流程做成了一个可以直接安装的桌面软件：本地界面操作、内置行情数据库、自动更新数据、9 个内置策略一键选股、结果表格与雪球链接、一键推送飞书、历史存档与策略回测统计，并新增龙虎榜买卖席位查询、自由组合条件的「我的策略」、支持自动刷新与统一 B/S 点的盘中预选、个股实时走势模块与版本更新提示。

> 9 个内置策略默认条件沿用项目原有逻辑（第 9 条「倍量主力多头」为新增），首次启动会写入策略库，之后可随时编辑、删除或恢复默认；自定义策略由用户自行组合条件。主力资金数据来自东方财富公开接口，离线或接口不可用时该条件不成立并在结果中提示。龙虎榜为交易所公开披露的买入前五 / 卖出前五席位（非单边前十）。统计与回测为历史复盘，不构成投资建议。

## 一、安装与使用

### macOS

1. 双击打开 `dist/Sequoia-X_1.5.0_arm64.dmg`（Apple 芯片）或对应架构的 dmg。
2. 把 `Sequoia-X` 拖进「应用程序」文件夹。
3. 首次启动会复制初始行情数据库（约 470MB），只需等待几秒到十几秒。
4. 如果提示「无法验证开发者」：在「应用程序」里右键点击 `Sequoia-X` → 打开；或到「系统设置 → 隐私与安全性」点击「仍要打开」。也可以在终端执行：

   ```bash
   xattr -dr com.apple.quarantine /Applications/Sequoia-X.app
   ```

当前构建为 ad-hoc 本地签名、未做 Apple 公证，所以只在本机直接构建时可以直接打开；通过网盘/微信传给别的 Mac 时通常需要在「隐私与安全性」里手动放行。

### Windows

在 Windows 上构建后会得到 `dist/Sequoia-X_Setup_1.5.0.exe`（Inno Setup 安装包）或免安装的 `dist/Sequoia-X/` 文件夹（双击其中的 `Sequoia-X.exe`）。

- 需要系统自带 **Microsoft Edge WebView2 Runtime**（Windows 11 默认已有，Windows 10 一般随 Edge 安装；缺失时到微软官网安装）。
- 未购买代码签名证书时，SmartScreen 可能提示「Windows 已保护你的电脑」，点击「更多信息 → 仍要运行」。

> PyInstaller 不能跨平台编译：macOS 上无法直接产出 Windows 的 exe。Windows 构建脚本已经准备好，在 Windows 电脑上按下面「构建 Windows 安装包」执行即可。

### 首次使用

1. **设置 → 飞书推送**：粘贴飞书机器人 Webhook 地址并保存（不会在界面中回显；配置保存在本地 `config.json`，权限 `600`）。
2. **概览 → 今日工作台**：点击「一键更新并选股」。程序会先更新数据库到最近一个已收盘交易日，再依次运行 9 个策略并保存记录；勾选「完成后推送飞书」时自动推汇总卡片和明细卡片（明细卡片中每只股票后只显示策略名称，不再附带策略条件说明）。
3. **选股结果**：查看去重后的股票列表，可按策略筛选、按代码/名称搜索、打开雪球链接、点击「席位」查看该股龙虎榜、导出 CSV。同时命中 2 个及以上策略的股票自动置顶并标出「共振 ×N」高亮行，可点击「多策略共振」筛选或点击 KPI「多策略共振」只看共振名单。
4. **龙虎榜**：按日期查看每日上榜个股，展开查看每个榜单的买入前五 / 卖出前五营业部席位（名称、买入、卖出、净额）；支持按代码/名称/营业部搜索，以及查询单只股票近期上榜记录。数据收盘后约 17:00 披露，缓存于本地 `lhb/`。
5. **我的策略**：9 个内置策略和自定义策略统一放在同一列表里，全部支持编辑、增删、启停、复制、导出与导入 JSON（RPS 排名、定增公告也已做成条件积木，可自由调整阈值/组合）；删除或改乱后可点「恢复内置默认」重置内置策略（自定义策略保留）。自由组合条件覆盖价格涨跌幅、量能、均线趋势、突破位置、K 线形态、相对强弱、事件、资金流向等（新增「均线多头排列」与「近5日主力净流入」条件），支持 AND/OR、单条件取反与试跑匹配。启用的策略参与选股、历史存档与飞书推送。
   - 新增内置策略 **倍量主力多头**（`VolumeMainForceBullStrategy`）：今日成交量 ≥ 昨日 3 倍；近 5 个交易日主力净流入合计 > 0（东方财富口径主力 = 超大单 + 大单）；MA5 > MA10 > MA20 > MA60；当日涨跌幅在 0%～10% 之间。收盘选股与盘中预选都会执行；旧版策略库升级时自动补充该策略，不覆盖自定义策略与用户已删除的其他内置策略。
6. **盘中预选**：交易时段（工作日 9:30–15:00）用全市场实时快照构造当日临时 K 线，按当前时点现价 / 成交量对启用策略即时求值，支持策略筛选、多策略共振筛选与搜索（共振股票同样置顶、高亮并标出「共振 ×N」）；结果仅在内存中展示，不写行情库、不存档历史、不推飞书，仅供收盘前参考，建议 14:30 后复核，收盘后以「仅选股」正式结果为准。
   - **统一 B/S 点**：按四套通达信公式合并判断——买点 B = 公式① `CROSS(BOLLB,WIDTH)` 或公式④ `BUY1/BUY2`（公式②、③为公式①的趋势过滤加强版，命中时在原因里标出）；卖点 S = 公式①「从上轨外回落带内」或公式④ `SELL1/SELL2`（跌破上轨 / 跌破中轨 MA20）。结果表格以单一红色 `B` / 绿色 `S` 徽章展示，悬停显示命中公式；点击代码、名称或「走势」直接进入该股实时走势页。
   - **自动刷新**：右上角可选「手动刷新 / 每 30 秒 / 每 60 秒 / 每 2 分钟」（默认 60 秒，选择会被记住），旁边显示下次刷新倒计时；只在交易时段、页面在前台且没有其他任务运行时自动执行，非交易时段自动暂停，离开页面即停止，切回后重新计时。
   - **新命中提示**：每次刷新（含手动）会与上一次结果对比，新出现的股票加「新」徽章并淡蓝高亮，结果头显示「本次新增 N 只」；自动刷新保留当前策略筛选、搜索词与输入焦点，且不弹完成提示。
   - **速度**：全市场实时快照改为并发分页拉取，约 5 秒取完（失败自动回退原接口），单次盘中预选整体约 15 秒；自动刷新任务失败时会在状态栏提示原因并按下个周期重试，遇到其他任务运行时会等待其完成。
7. **个股走势**：左侧导航新增模块，可搜索任意 A 股（代码或名称）。页面上方展示实时价格、涨跌幅、今开 / 最高 / 最低 / 昨收 / 成交量 / 成交额与今日 B/S 触发摘要；中间为实时分时走势图（价格线、均价线、昨收基准、成交量柱，悬停查看任意分钟）与日 K 线（BOLL(20,2) 三轨 + 近 60/120 日统一 B/S 标记）；下方为今日 B/S 触发记录表。
   - **分时 B/S 触发点**：盘中按腾讯实时分时逐分钟回算，价格走到触发条件的分钟就在分时线对应价位标出 `B` 或 `S` 并保留；同一方向在未出现反向信号前不重复标记（B → S → B 事件序列）。悬停徽章可看时间、价位与命中公式。
   - **自动刷新**：交易时段每 10 秒自动刷新，非交易时段或页面在后台暂停，非交易时段展示最近一个交易日的完整分时与当天触发记录。
8. **版本更新提示**：启动时自动检查 GitHub 最新 Release（结果缓存 6 小时，离线时静默跳过，不影响使用）。发现新版本时顶部显示提示条并标出侧栏版本号，可查看更新说明并前往下载页（在系统浏览器打开），也可忽略当前版本；「设置 → 关于」里可随时手动检查更新。
9. **历史记录**：每次选股都会存档，可回看任意一次结果或重新推送飞书。
10. **策略统计**：7 个技术策略的历史信号回测（新增的「倍量主力多头」依赖历史资金流数据，暂不纳入回测），支持近 1 月 / 近 3 月 / 近 1 年 / 全部；口径为信号日收盘后选出、t+1 开盘买入，分别持有到 t+1/t+2/t+3/t+4 收盘卖出。

### 数据更新说明

- 优先尝试 Baostock 主源；被限流/拉黑或网络不可用时自动切换到新浪备用源。
- 新浪备用链路：收盘快照 → 历史日线（后复权按库内前收比例缩放）→ 分钟线聚合兜底（用于 689009 等特殊标的）。
- 每个交易日写入后自动校验覆盖率（≥ 前一交易日只数的 95%）、价格合法性与重复行。
- 非交易日、盘中未收盘等情况会自动识别，不会写入脏数据。
- 盘中预选不写入数据库；它用新浪实时快照临时参与计算，与收盘后的正式日线数据相互隔离。
- 个股走势页的分时与报价来自腾讯行情（只读展示），日 K 使用本地后复权数据；今日尚未入库时按盘中预选相同口径缩放成临时 K 线，不写库。
- 「倍量主力多头」的主力资金条件使用东方财富公开资金流接口（今日 / 5日 / 10日主力净流入），全市场并发拉取后缓存 90 秒；接口不可用时该策略返回空结果并在选股 / 盘中预选页面提示原因。

## 二、数据保存位置

| 平台 | 目录 |
| --- | --- |
| macOS | `~/Library/Application Support/Sequoia-X/` |
| Windows | `%APPDATA%\Sequoia-X\` |

目录内包含：

- `sequoia_v2.db`：行情数据库（种子数据截至 2026-12-18，共 718 个交易日、5215 只股票）。
- `stock_names.csv`：股票名称缓存。
- `config.json`：飞书 Webhook、自动推送开关。
- `app_state.db`：选股运行记录。
- `analytics_cache.json`：策略统计缓存。
- `custom_strategies.json`：策略库（9 个内置策略 + 自定义策略，支持编辑/增删/导入导出，旧版升级自动补充新增内置策略且不丢失原有修改）。
- `lhb/`：龙虎榜按日缓存。
- `exports/`：导出的 CSV 与自定义策略 JSON。
- `last_task.log`：最近一次任务日志。

可用环境变量 `SEQUOIA_APP_DATA` 指定其他数据目录（例如测试时）。升级新版本 App 不会覆盖用户数据目录里的数据。

## 三、开发模式运行

```bash
uv sync --extra dev --extra desktop
.venv/bin/python run_app.py                 # 直接打开桌面窗口
SEQUOIA_APP_PORT=8765 .venv/bin/python -m sequoia_x.app.server   # 只启动本地 API，浏览器访问
SEQUOIA_HEADLESS=1 .venv/bin/python run_app.py                    # 无窗口模式，打印 SEQUOIA_URL
SEQUOIA_SELFTEST=1 .venv/bin/python run_app.py                    # 检查依赖与数据源库是否完整
```

## 四、重新构建

### macOS

```bash
bash packaging/build_mac.sh
```

脚本依次生成图标、PyInstaller 打包 `.app`、ad-hoc 签名、用 `hdiutil` 生成 `dist/Sequoia-X_1.5.0_<arch>.dmg`。

### 构建 Windows 安装包

在 Windows 电脑上：

1. 安装 Python 3.10+（勾选 Add python.exe to PATH）。
2. 在项目根目录双击运行 `packaging\build_windows.bat`（或在命令行执行）。
3. 脚本会安装依赖、生成图标、用 `packaging\sequoia.spec` 打包出 `dist\Sequoia-X\Sequoia-X.exe`。
4. 如果本机装了 [Inno Setup 6](https://jrsoftware.org/isinfo.php)，脚本会自动编译 `packaging\sequoia_setup.iss`，在 `dist\` 下生成 `Sequoia-X_Setup_1.5.0.exe`。

Windows 打包同样内置种子数据库（约 470MB），所以安装包/目录体积会比较大，这是正常的。

## 五、打包自检

构建完成后可执行：

```bash
# macOS 示例：用独立数据目录无窗口启动
SEQUOIA_HEADLESS=1 SEQUOIA_APP_DATA=/tmp/seq-testdata \
  ./dist/Sequoia-X.app/Contents/MacOS/Sequoia-X

# 检查依赖（numpy / pandas / akshare / baostock / webview）
SEQUOIA_SELFTEST=1 ./dist/Sequoia-X.app/Contents/MacOS/Sequoia-X
```

Windows 下在 `dist\Sequoia-X\` 目录执行 `set SEQUOIA_SELFTEST=1 && Sequoia-X.exe`（无控制台时可在 cmd 中查看返回码）。

## 六、文件说明

| 文件 | 作用 |
| --- | --- |
| `sequoia_x/app/` | 桌面版后端：路径、配置与状态、数据更新、选股执行、统计、本地 HTTP 服务、桌面窗口 |
| `sequoia_x/app/web/` | 前端页面（原生 HTML/CSS/JS，无外部 CDN 依赖，离线可用） |
| `run_app.py` | 桌面版入口，也是 PyInstaller 入口 |
| `packaging/sequoia.spec` | PyInstaller 配置（macOS / Windows 共用） |
| `packaging/make_icon.py` | 生成 icon.png / icon.icns / icon.ico |
| `packaging/build_mac.sh` | macOS 一键构建脚本 |
| `packaging/build_windows.bat` + `sequoia_setup.iss` | Windows 构建与 Inno Setup 安装包脚本 |
| `tests/test_app.py` | 桌面版模块单元测试 |
| `tests/test_features.py` | 龙虎榜与自定义策略单元测试 |

## 七、GitHub Actions 自动构建（Windows + macOS）

仓库已提供 `.github/workflows/build-desktop.yml`：代码推送到 GitHub 后，Actions 会自动在
`macos-14`（Apple Silicon）和 `windows-latest` 上分别打包，无需本地安装 Windows/Mac 构建环境。

### 一次性准备

1. 把代码推送到你自己的 GitHub 仓库（`master` 或 `main` 分支）。
   仓库需要包含 `data/stock_names.csv` 和 `data/analytics_cache.json`（`.gitignore` 已放行），
   但**不需要也不应该提交 470MB 的 `sequoia_v2.db`**。
2. 在仓库的 **Releases** 页面新建一个标签为 `seed-v1` 的 Release（不是 `v*` 标签，不会触发打包），
   把压缩后的种子库 `sequoia_v2.db.gz` 作为附件上传。仓库本地可用以下命令生成：

   ```bash
   mkdir -p dist && gzip -c data/sequoia_v2.db > dist/sequoia_v2.db.gz
   ```

   默认下载地址为：
   `https://github.com/<owner>/<repo>/releases/download/seed-v1/sequoia_v2.db.gz`
   如果种子库放在其他地址，可在仓库 **Settings → Secrets and variables → Actions → Variables**
   新增变量 `SEED_DB_URL` 指向直链（支持 `.gz` 或未压缩 `.db`）。

### 触发与产物

- 推送到 `master` / `main`，或在 Actions 页面手动点击 **Run workflow**：仅构建并上传 artifact。
- 推送 `v` 开头的标签（如 `v1.5.0`）：构建完成后自动创建 GitHub Release 并附上安装包。
- 产物：
  - macOS：`Sequoia-X_1.5.0_arm64.dmg`、`Sequoia-X_1.5.0_macOS_arm64.zip`
  - Windows：`Sequoia-X_Setup_1.5.0.exe`、`Sequoia-X_1.5.0_windows_x64_portable.zip`
- 每次构建会先下载种子库并运行 `tests/test_app.py`、`tests/test_strategy.py`、`tests/test_data_engine.py`。
- 自动构建产物未做 Apple 公证 / Windows 代码签名，首次打开仍需按前面说明手动放行。

## 八、注意事项

- 飞书 Webhook 等同机器人写权限，请勿把 `config.json` 或 `.env` 发给他人。
- 行情数据来自公开接口（Baostock、新浪财经），接口限流或网络异常时更新可能失败，失败不会清空已有数据，稍后可重试。
- 盘中点击更新只会补到上一个已收盘交易日；15:05 之后才会把当天作为目标交易日。
- 选股结果、历史统计均为程序按既定策略计算的结果，历史表现不代表未来收益。
