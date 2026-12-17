# 上下文交接文档（2026-12-17）

## 速览：当前现场

- 工作区：`C:\Users\Lenovo\Desktop\git`；企业官网工程：`C:\Users\Lenovo\Desktop\git\企业官网`（下文相对路径均以工程根为准）。
- 技术栈：Vue 3.5 + Vue Router 5.6 + Vite 8.4.4；Django 6.1.4 + Django Admin/SimpleUI 2026.1.13 + SQLite；Python 3.12.10；Node v26.15.0。
- Git：仓库根在工作区；当前代码基于 `origin/main=f02d60c 添加企业官网项目` 提交并推送到 GitHub 的 `main`。此前本地 `67220d4 修复bug` 与 `origin/main` 树相同但历史分叉；已将 `main` 对齐到 `origin/main` 后再提交本次改动，没有 force push。原本地提交保留在备份分支 `archive/local-main-67220d4`，另保留了分支 `动物`（cb5b6d7）。
- 提交范围：网站页面、持久化功能、相关迁移/测试/文档和本文件已入库；根 `food.txt` 的删除是早期测试文本的本地变动，与网站无关，**未提交、未上传**，仍保留在工作区。
- 运行状态（2026-12-17 晚实测）：`127.0.0.1:8000`（Django，PID 14120，`C:\Program Files\Python312\python.exe manage.py runserver 127.0.0.1:8000 --noreload`）与 `127.0.0.1:5173`（Vite，PID 47776，`node.exe .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 5173`）均在监听，5173 首页与 `/api/*` 返回 200。后台开发服务器带 `--noreload`，改 Python 代码后需手动重启。
- 当前数据库快照（同日读取）：`HomeConfig` crop=萝卜苗、bed_count=1、growth_start_date=2026-12-17（按当天算第 1 天/播种阶段，进度 3%）；`Product`=3 条；`Part`=11 条（种子为 12 条，**缺 `p-driver` 补光驱动电源 100W**）；`SensorMatrixItem`=6 条；`ControlLog`=3 条；`DeviceState`：light、fan 开启，humid、fert、shade 关闭；`Feedback`=1 条；用户仅 `senye`（staff + superuser，密码不在仓库）。
- 文档：本文件已覆盖旧的根 `CONTEXT.md` 并上传到 GitHub 仓库根目录；`D:\企业官网\CONTEXT.md` 是更早旧版，`企业官网/agent.md` 是最新开发约定。注入的 key memory 中“页面只改前端/localStorage”等旧表述已过期，以本文件、agent.md 与实际代码为准。

## 项目目标

- 为「AI 多模态育苗生长监测与分析平台（育苗智眼）」建设企业官网。
- 前台：Vue SPA，固定导航 `首页 / 产品 / 零件 / 控制 / 意见反馈`；蓝白配色、现代简洁、动画约 0.1–0.6s；保持桌面与移动端可用。
- 产品约束：展示 3 款产品；无价格；零件不显示库存、购买/咨询入口，并注明不单独对外销售。
- 当前阶段：完成官网基础与**全部可编辑/可操作数据的后台持久化**并已上传 GitHub；尚未接入真实 STM32/传感器，控制页环境读数和官网部分统计仍是前端演示数据；尚未做生产部署。
- 需求已演进：早期“页面功能只改前端、不修改后端”的约束已由用户后续要求推翻（用户明确要求后台持久化、在站点管理中维护内容）；反馈模块仍是原有 Django 后端。

## 已完成的工作

- **Git / GitHub**
  - 文件夹初始化为 Git 仓库并 push 到 `https://github.com/senye-1/git.git`（main）；初始 commit `3f6cc53`，含 README、.gitignore、食品文本等早期内容。
  - 处理过 `动物` 分支合并（`cb5b6d7`）；后续网站源码通过 `f02d60c 添加企业官网项目` 推送。
  - `企业官网/` 原有嵌套 `.git` 已移到 `C:\Users\Lenovo\Desktop\git\.git\qiyeguanwang-nested.git.bak`，现在是根仓库子目录，勿再建嵌套仓库。
  - GitHub 直连不稳定，仓库本地已设 `http.proxy=http://127.0.0.1:7897`；PAT 存在 Windows 凭据管理器（不要把令牌写进仓库）。
- **意见反馈（core，原有）**
  - `Feedback` 表（SQLite `yi-jian`）、`POST /api/feedback/`（CSRF 豁免，返回 `{ok,id,ticket}`）、SimpleUI 后台列表/数据概览；新增/改/删通过 signals 自动刷新根目录 `意见反馈.csv`。
  - 联系方式：邮箱 `war200810@qq.com`、热线 `185-4290-7944`、服务时间「全天」。
- **sitecontent：首页配置 / 产品 / 零件 / 多模态感知矩阵（已持久化）**
  - `HomeConfig` 单例：苗种、在监苗床数、播种日期 `growth_start_date`（API 字段 `growthStartDate`）；首页可编辑苗种/苗床，拥有 `can_edit.home` 才显示编辑入口。
  - 首页「当前生长阶段」可调、按天自动变化：可由下拉阶段或直接输入当前天数（1–9999）设置；前端换算回 `growthStartDate` 存库；每 30 秒刷新日期，跨天会自动推进。
  - `Product` / `Part`：完整后台数据模型 + API；前台登录具备权限时支持**搜索、分类、新增、编辑、删除**，匿名只读；删除使用页面内自定义确认弹窗。
  - `SensorMatrixItem`：多模态感知矩阵 6 条默认项；只读 API 给首页读取；**仅 Django 后台**「网站内容 → 多模态感知矩阵」可新增/编辑/删除/排序（用户说的“站点管理”按 Django admin 实现，前台没有编辑入口）。
  - 旧版 localStorage 数据仅在数据库仍为默认种子时，由登录用户打开前台自动导入一次（`seedling-home-config/products/parts` 旧键 → `seedling-*-server-v1` 标记），之后 localStorage 不再是持久化存储。
- **control：控制日志 + 设备状态（已持久化）**
  - `ControlLog`：`GET/POST /api/control/logs/`，默认返回最新 8 条，支持单条/批量追加；旧演示 3 条由数据迁移种子。
  - `DeviceState`：5 台设备（light 补光灯组、fan 循环风机、humid 加湿泵、fert 水肥泵、shade 遮阳帘），`GET /api/control/devices/`，`PUT /api/control/devices/<key>/` 提交 `{on: bool}`；状态变化与一条 manual 控制日志在同一事务写入，状态相同则幂等。
  - 控制页固定为**纯手动模式**：已移除自动/手动开关、策略阈值滑块、保存并下发按钮；日志与设备开关均走后端持久化。
  - 当前仍为模拟的部分：环境温度/湿度/光照/CO2 的随机抖动读数、批次 B-07 展示文案；没有真实串口/传感器接入。
- **首页视觉/内容修改**
  - 移除「智能预警」卡片、3 条模拟预警、相关 CSS，以及首屏“提前预警环境风险”的表述；底部 CTA 保留并改为整行居中。
  - 首页「多模态感知矩阵」由静态数组改为 `/api/sensor-matrix/` 读取。
  - 首页「在线传感器」数量从 `Part` 中 `cat === 'sensor'` 的条数动态计算；「平均健康指数」「平均日增高」等仍是静态展示。
- **文档**
  - `企业官网/agent.md` 已更新：应用/模型/API、持久化约定、校验清单、已知限制（本文件是交接摘要）。
  - `企业官网/docs/控制板块接入STM32串口方案.md`：本地 Django + 独立 `serial_worker` + JSON Lines 串口协议 + STM32 接入的完整方案；**尚未实施**，等硬件/平台确认。
- **验证（已做）**
  - `python manage.py check` 通过；`makemigrations --check --dry-run` 显示无变化；`python manage.py test -v 1` → **18 个测试通过**（最新重跑 exit 0）；`npm.cmd run build` 成功（Vite 8.4.4，42 modules）。
  - 真实无头 Edge/CDP 回归：首页增长阶段调整/刷新保留/模拟跨日、零件与产品新增改删+刷新（用临时管理员会话，测后清理并恢复数据库）、控制日志写入与刷新、设备开关刷新后保留、匿名看不到首页编辑按钮；均通过，测试用户/数据已清理。
  - 历史 E2E 使用过的临时目录都已删除；当前不残留测试账号（仅 senye）。

## 关键决策和技术选型（及原因）

- **Vue SPA + Django 仅提供 /admin 与 /api**：前台交互由 Vue 承担；Django 模板不用于首页，避免两套前端。Vite 代理 `/api` → `127.0.0.1:8000`。
- **内容存 SQLite（`sitecontent`）+ 控制存 `control`**：页面编辑的数据跨浏览器/设备一致，刷新/重启不丢；两个 app 按领域拆分，模型、API、admin、迁移各自独立。
- **数据模型种子放迁移**：`defaults.py` + data migrations 保证新库一启动就有 3 产品/12 零件/6 矩阵项/3 日志/5 设备；旧静态数据直接成为数据库默认值。
- **首页与产品/零件的写权限**：Django staff + 对应模型 add/change/delete 权限；匿名公开只读；`/api/session/` 返回 `can_edit`，前端据此显示“更改/新增/编辑/删除”。所有写接口要求 CSRF；Vite `changeOrigin` 导致 Origin 为 5173，`settings.py` 已把 `http://127.0.0.1:5173`、`http://localhost:5173` 加入 `CSRF_TRUSTED_ORIGINS`。
- **多模态感知矩阵只在 Django Admin 维护**：用户说“在站点管理中更改”，所以后台「网站内容 → 多模态感知矩阵」增删改排序；对外只读 API，避免前台再放一个管理入口。
- **生长阶段用“播种日期”驱动**：阶段阈值保留 1/4/8/14/22 天；周期取 29 天，进度=`min(100, round(day/29*100))`（原静态“第18天 62%”对应此公式）；选择阶段或输入天数最终都换算成 `growthStartDate = 今天 - (天数-1)`，便于自动跨天推进。默认 `今天-17 天`；该 29 天/62% 是沿用原 UI 的推断，不是农学标准。
- **控制日志 + 设备状态采用公开可写 + CSRF**：为保持原控制页公开交互，没有加 staff 限制（与首页/产品/零件的管理员写权限不同）；接入真实硬件/上生产前必须加鉴权、频率限制与安全联锁。
- **设备状态和日志同事务**：`toggle` 只有状态确实变化才新增一条 `manual` 日志；重复相同状态幂等，避免刷新/双击产生垃圾日志。
- **删除确认用页内 Modal**：真实浏览器日志证明 `window.confirm` 被环境拦截/自动取消时 DELETE 请求根本不发；改用组件内确认弹窗后零件/产品删除可通过真实点击完成。
- **不使用 SimpleUI 自定义 admin actions**：Django 6.1 + SimpleUI 下会报 `TypeError: Object of type ActionLocation is not JSON serializable`；反馈 CSV 导出改 signals。
- **GitHub 走代理不走直连**：本机 hosts 固定 IP 很脆弱，直连会 `Connection was reset/timeout`；仓库本地 `http.proxy=http://127.0.0.1:7897`。GitHub 仓库公开，`SECRET_KEY` 已在源码中，生产上线前必须改。

## 当前文件结构 / 代码要点

```text
C:\Users\Lenovo\Desktop\git\
├─ README.md / .gitignore / CONTEXT.md(本文件)
├─ food.txt（当前被删除，D 状态）
├─ 电路图/（未跟踪）
└─ 企业官网/
   ├─ manage.py / db.sqlite3(忽略) / agent.md
   ├─ website/        settings.py(INSTALLED_APPS+CSRF_TRUSTED_ORIGINS)、urls.py
   ├─ core/           Feedback / FeedbackOverview / signals / feedback_export / templates / migrations
   ├─ sitecontent/    models.py / views.py / urls.py / admin.py / defaults.py / tests.py
   │  └─ migrations/  0001_initial、0002_seed_defaults、0003_homeconfig_growth_start_date、0004_sensormatrixitem、0005_seed_sensor_matrix
   ├─ control/        models.py / views.py / urls.py / admin.py / defaults.py / tests.py
   │  └─ migrations/  0001_initial、0002_seed_defaults、0003_devicestate、0004_seed_device_states
   ├─ docs/           控制板块接入STM32串口方案.md
   ├─ frontend/
   │  ├─ vite.config.js   /api → 127.0.0.1:8000
   │  └─ src/
   │     ├─ api/sitecontent.js      统一 API 封装（含 CSRF）
   │     ├─ utils/growthStage.js    生长阶段计算
   │     └─ views/                  HomeView / ProductsView / PartsView / ControlView / FeedbackView
   └─ .venv(忽略) / frontend/node_modules(忽略) / frontend/dist(忽略)
```

### 后端模型与接口

- **sitecontent**
  - `HomeConfig`（单例 id=1）：`crop`、`bed_count`(1–9999)、`growth_start_date`。
  - `Product`：`key`（唯一，新建 `product-<uuid12>`）、`name`、`cat_key`(hardware/software/solution)、`icon`、`tag`、`summary`、`features`(JSON)、`points`(JSON)、`sort_order`、时间戳。
  - `Part`：`key`（新建 `part-<uuid12>`）、`name`、`model`、`cat`(sensor/actuator/controller/structure)、`icon`、`specs`(JSON)、`sort_order`、时间戳。
  - `SensorMatrixItem`：`name`、`value`、`level`(0–100)、`icon`、`state`、`tone`、`sort_order`、时间戳。
  - 路由（挂在 `/api/`）：`GET /api/session/`；`GET/PUT /api/home-config/`；`POST /api/home-config/import-legacy/`；`GET /api/sensor-matrix/`；`GET/POST /api/products/`、`GET/PUT/PATCH/DELETE /api/products/<key>/`；`POST /api/products/import-legacy/`；`GET/POST /api/parts/`、`GET/PUT/PATCH/DELETE /api/parts/<key>/`；`POST /api/parts/import-legacy/`。
- **control**（前缀 `/api/control/`）
  - `ControlLog`：`log_type`(auto/manual/warn/info)、`text`(≤200)、`created_at`。
  - `DeviceState`：`device_key`(light/fan/humid/fert/shade)、`name`、`is_on`、`updated_at`。
  - 路由：`GET/POST /api/control/logs/?limit=`；`GET /api/control/devices/`；`PUT /api/control/devices/<device_key>/`（`{on: bool}`）。
- **core**：`POST /api/feedback/`。
- API 约定：统一 JSON；错误为 `{error: '中文提示'}`；POST/PUT/PATCH/DELETE 除反馈类旧接口外均要 `X-CSRFToken`（前端 `api/sitecontent.js` 自动从 `csrftoken` cookie 取，必要时先 `GET /api/session/`）。

### 前端要点

- `api/sitecontent.js`：`request()`（JSON、same-origin、CSRF）、`getSession`、`getHomeConfig/saveHomeConfig/importLegacyHomeConfig`、`getProducts/createProduct/updateProduct/deleteProduct/importLegacyProducts`、`getParts/createPart/updatePart/deletePart/importLegacyParts`、`getSensorMatrix`、`getControlLogs/createControlLogs`、`getControlDevices/setControlDevice`。
- `utils/growthStage.js`：`GROWTH_STAGES`、`describeGrowthDay`、`computeGrowth`、`growthDateForDay`、`defaultGrowthStartDateKey`、`todayDateKey`、`shiftDateKey` 等；阶段起点 1/4/8/14/22 天、总周期 29 天。
- `HomeView.vue`：`getSession/getHomeConfig/getParts/getSensorMatrix` → 渲染首页；`config`/`configDraft`、`growthEditing`、`modalities`、`matrixLoaded/matrixError`、`loadError`、`canEdit`、`savingConfig`；`openGrowthEditor`/`saveGrowthStage`；旧 localStorage 一次性导入；在线传感器数为 `parts.filter(p => p.cat === 'sensor').length`；`modalities` 改为 API 数据后 `:key="m.id"`。
- `ProductsView.vue` / `PartsView.vue`：列表 + 搜索/分类 + 新增/编辑/删除；删除按钮先开页内确认弹窗（不是 `window.confirm`）；所有写操作 await API，按 `session.can_edit.products/parts` 控制入口。
- `ControlView.vue`：无自动模式/策略；`loadLogs()` + `loadDevices()`；设备切换调 `setControlDevice`；成功后把接口返回的 `log` 前插到日志并截 8 条；未加载/错误/空数据都有 UI 提示；环境读数仍为 2.5s 随机演示。
- 测试：`sitecontent/tests.py`、`control/tests.py` 共 18 项；`python manage.py test -v 1` 通过。前端构建用 `npm.cmd run build`。

## 遇到的问题与已解决的坑

- **GitHub 直连失败**：`github.com` TLS/连接重置，`git push` 超时；改为本地代理 `127.0.0.1:7897` 后成功，仓库本地设 `http.proxy`。早期改 hosts 固定 IP 多次失效，现不应依赖 hosts。
- **本地 main 与 origin/main 曾分叉**：两个提交树完全相同（见速览）但历史不同；已保留原提交为本地备份分支 `archive/local-main-67220d4`，将 `main` 对齐到 `origin/main` 后提交并推送，没有 force push、没有丢失文件。
- **旧 localStorage 数据覆盖风险**：只有在数据库仍等于默认种子时才允许一次性导入旧浏览器数据；否则会覆盖后台编辑。不要移除 `seedling-*-server-v1` 标记逻辑。
- **Vite dev 的 CSRF**：`changeOrigin: true` 使 Origin 仍为 5173；必须保留 `CSRF_TRUSTED_ORIGINS` 且前端写请求带 `X-CSRFToken`，否则 403。
- **编辑入口不见了**：`can_edit.*` 只对已登录 staff 且具权限的账号为 true；需先登录 `http://127.0.0.1:8000/admin/`（senye）再刷新首页/产品/零件页面。匿名只读。
- **自动化测试 SimpleUI 登录**：登录页使用 Vue/ElementUI，没有 `#id_username` 常规表单；浏览器自动化可用 Django `Client.force_login`/临时 session cookie 注入。测试完必须恢复 DB 快照、删临时用户/session、停 Edge、删 `%TEMP%`/`.dsh-tmp`。
- **删除请求没有到后端**：不是权限或 CSRF；原生 `window.confirm` 被拦截时函数提前 return。已改页内确认弹窗（products + parts）。不要改回原生 confirm/alert。
- **Django runserver + `--noreload`**：当前 8000 进程不热重载，修改 Python 后需手动重启；Vite 5173 会 HMR。
- **SimpleUI + custom actions 500**：`ActionLocation is not JSON serializable`；已避开，反馈导出用 signals。
- **PowerShell / 中文编码**：API 通过 `Invoke-RestMethod` 或 Python 控制台显示中文可能乱码，先设 `[Console]::OutputEncoding=[Text.Encoding]::UTF8`、`$env:PYTHONIOENCODING='utf-8'`；浏览器/API 实际是 UTF-8。
- **Node/Python 路径**：Node v26.15.0 在 `C:\Program Files\nodejs` 与 `C:\Users\Lenovo\AppData\Local\Programs\nodejs` 都有；`.venv\Scripts\python.exe` 是测试/管理命令使用的 Python 3.12.10（当前 8000 的 runserver 是系统 Python 312 启动）。`npm.cmd run build` 成功（42 modules）。
- **统计数字首屏动画**：无头浏览器截图/读取若太早会看到 count-up 中间值（如 4/5 路、1 床），等待约 1 秒后才是最终值；不要据此误判数量错误。
- **p-driver 缺失**：当前 11 条零件，默认种子第 12 条 `p-driver`（补光驱动电源 100W，structure）不见；历史上没查到明确删除操作，恢复前先跟用户确认。
- **安全/上线遗留**：`DEBUG=True`、`SECRET_KEY` 硬编码、`ALLOWED_HOSTS=[]`、没有 `requirements.txt`、Vue `dist` 还没由 Django 托管；仓库公开，控制页写接口公开可写。真实部署前必须处理。

## 下一步待办

1. **Git 状态**：分叉已解决并上传（见速览）。后续改动先 review 再 commit；不要 force push。工作区仅剩未上传的 `food.txt` 删除，请按需保留/恢复，不要误提交。
2. **已上传范围**：企业官网源码（含 `control/`、`sitecontent/`、`frontend/src/api/`、`frontend/src/utils/`、`docs/`、迁移/测试）、`agent.md`、`website/settings.py`、`website/urls.py` 与本文件；`.venv`、`node_modules`、`dist`、`db.sqlite3`、缓存/导出 CSV 等按 `.gitignore` 未上传。根目录 `电路图/` 是空目录，Git 不跟踪空目录。
3. **核对缺失的 p-driver**：若为用户误删可恢复（`Part` 默认种子在 `sitecontent/defaults.py`）；否则保留现状。
4. **继续真实控制功能**（若用户确认）：按 `企业官网/docs/控制板块接入STM32串口方案.md` 与用户确认 STM32 型号、COM 口、传感器/执行器、是否允许改固件、自动策略与权限；当前只有演示控制/无串口。
5. **生产化**：设置 `DEBUG=False`、环境变量 `SECRET_KEY`、`ALLOWED_HOSTS`、导出 `requirements.txt`、Vue dist 静态托管/反向代理；控制写接口加管理员鉴权/频率限制后才可对外。
6. **长期记忆整理**：memory 的 key 条目仍有过期内容（localStorage/仅改前端），新会话以本文件与 agent.md 为准；必要时在用户确认后更新。
7. **运行/验证命令**：在 `企业官网` 下 `.\.venv\Scripts\python.exe manage.py check` / `test`；在 `frontend` 下 `npm.cmd run build`；启动后端 `python manage.py runserver 127.0.0.1:8000`，启动前端 `npm run dev -- --host 127.0.0.1 --port 5173`（若当前 8000/5173 进程退出再启动）。
