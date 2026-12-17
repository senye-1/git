# agent.md — 企业官网项目开发指南

本文件面向 AI 编码代理和开发者，说明本项目的结构、技术栈、运行方式与开发约定。

## 项目概览

企业官网项目，采用前后端分离架构：

- **后端**：Django 6.1.4（Python 3.12.10），项目包 `website`，业务应用 `core`（意见反馈）、`sitecontent`（首页配置、多模态感知矩阵、产品、零件）与 `control`（控制日志）
- **后台管理**：Django Admin + Simple UI（`django-simpleui 2026.1.13`），默认中文界面
- **前端**：Vue 3.5 + Vue Router 5.6 + Vite 8（位于 `frontend/`），Node.js v26.15.0 + npm
- **数据库**：SQLite（`db.sqlite3`）
- **接口前缀**：`/api/`；前台已完全由 Vue 单页应用承担，Django 仅保留 `/admin/` 与 `/api/`

## 目录结构

```
企业官网\（项目根目录）
├─ .venv\                  Python 3.12 虚拟环境（不提交）
├─ manage.py               Django 管理入口
├─ db.sqlite3              开发数据库
├─ website\                Django 配置：settings.py / urls.py / wsgi.py / asgi.py
├─ core\                   业务应用：意见反馈：views.py / urls.py / models.py / admin.py / signals.py / migrations\ / templates\
├─ sitecontent\            业务应用：首页配置、多模态感知矩阵、产品、零件：models.py / views.py / urls.py / admin.py / defaults.py / migrations\
├─ control\                业务应用：控制日志：models.py / views.py / urls.py / admin.py / defaults.py / tests.py / migrations\
├─ frontend\               Vue 3 前端工程
│  ├─ src\api\sitecontent.js  首页/感知矩阵/产品/零件/控制日志/设备状态 API 封装
│  ├─ src\App.vue          整体布局：顶部导航 + <RouterView> + 页脚
│  ├─ src\router\index.js  路由表
│  ├─ src\views\           页面组件（HomeView / ProductsView / PartsView / ControlView / FeedbackView）
│  ├─ src\assets\main.css  全局样式变量与通用类（.container / .page / .btn 等）
│  └─ vite.config.js       开发代理：/api → http://127.0.0.1:8000
└─ agent.md                本文件
```

## 本地开发

### 启动后端（在项目根目录，PowerShell）

```powershell
. .\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000
```

### 启动前端

```powershell
cd frontend
npm run dev
```

### 访问地址

| 服务 | 地址 |
|---|---|
| 前台网站（Vue） | http://127.0.0.1:5173/ |
| 后台管理（Simple UI） | http://127.0.0.1:8000/admin/ |
| 后端 API 示例 | http://127.0.0.1:8000/api/home/ |

> 超级管理员账号 `senye` 已存在（Django 默认 User 模型，昵称存于 `first_name`，密码见后台管理，不写入本项目文件）。Django 原生根路径 `/` 返回 404 属正常现象。

### 环境注意事项（Windows）

- PowerShell 当前用户执行策略已设为 `RemoteSigned`，可直接运行 `Activate.ps1`
- Node.js 安装在 `C:\Users\Lenovo\AppData\Local\Programs\nodejs` 并已加入用户 PATH；若终端提示找不到 `node`/`npm`，请新开终端
- 本地开发不需要 CORS 配置：前端请求相对路径 `/api/...`，由 Vite 开发代理转发到 Django
- Vite 代理使用 `changeOrigin: true`，写请求的 Origin 为前端地址；`website/settings.py` 已将 `http://127.0.0.1:5173` 与 `http://localhost:5173` 加入 `CSRF_TRUSTED_ORIGINS`，如修改前端端口需同步更新

## 常用命令

```powershell
# 后端
. .\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py test
python manage.py shell -c "from django.contrib.auth import get_user_model; print(get_user_model().objects.count())"

# 前端（在 frontend 目录）
npm run build
npm run preview
```

Python 依赖安装：先激活 `.venv`，再执行 `python -m pip install <包>`。当前尚无 `requirements.txt`。

## 开发约定

- **新增 API**：在对应应用的 `views.py` 编写视图（JSON 接口优先使用 `JsonResponse` / DRF），在对应应用的 `urls.py` 注册路由；`core`、`sitecontent` 与 `control` 的路由均挂在 `/api/` 前缀下
- **前端调用 API**：使用相对路径 `/api/...`（例如 `fetch('/api/home/')`），开发环境经 Vite 代理访问后端
- **新增页面**：在 `frontend/src/views/` 新建视图组件，在 `frontend/src/router/index.js` 用懒加载注册路由，并在 `frontend/src/App.vue` 的导航中添加入口
- **界面语言**：全站中文；`LANGUAGE_CODE = 'zh-hans'`、`TIME_ZONE = 'Asia/Shanghai'`
- **Simple UI**：`'simpleui'` 必须位于 `INSTALLED_APPS` 中 `'django.contrib.admin'` 之前，负责后台主题与中文默认界面
- **前后端职责**：不要在 Django 中恢复模板首页/前端页面；Django 只提供 API 与后台，前台页面全部写在 Vue 中
- **模型变更**：修改 `core/models.py`、`sitecontent/models.py` 或 `control/models.py` 后必须执行 `makemigrations` 与 `migrate`，并同步在对应应用的 `admin.py` 注册
- **意见反馈**：`core.models.Feedback` 对应 SQLite 表 `yi-jian`，提交接口为 `POST /api/feedback/`；每次新增、修改、删除后由 `core/signals.py` 自动刷新项目根目录的 `意见反馈.csv`（UTF-8 BOM，WPS 可直接打开）
- **后台「反馈表单」菜单**：一级菜单名来自 `core/apps.py` 的 `CoreConfig.verbose_name = '反馈表单'`；二级菜单「反馈列表」= `FeedbackAdmin`（实时查询 `yi-jian` 表），「数据概览」= 代理模型 `FeedbackOverview`（`proxy = True`，不建新表），其 `changelist_view` 渲染 `core/templates/admin/core/feedback_overview.html`，统计与明细均来自 `Feedback.objects` 的真实数据。新增/删除模型后需刷新后台；新建模板目录后若模板找不到，重载/重启 runserver 以刷新模板目录缓存
- **界面样式**：全站采用蓝白配色，统一使用 `frontend/src/assets/main.css` 中的 CSS 变量（`--accent`、`--accent-2`、`--accent-3`、`--bg`、`--text`、`--heading`、`--muted`、`--line` 等）与通用类；动画保持轻量，`animation`/`transition` 时长约 0.1–0.6s，卡片入场延迟 ≤250ms
- **产品与零件展示**：初始数据为 3 款产品（多模态苗情监测站、SeedlingAI 分析平台、智慧育苗整体方案）与 12 个零件，可在后台或具备权限的前台编辑入口维护；不显示价格，零件不显示库存状态，也不提供采购/咨询入口，文案说明零件不单独对外销售
- **首页、多模态感知矩阵、产品、零件已改为后台持久化（`sitecontent` 应用）**：
  - 默认数据来自迁移 `sitecontent/migrations/0002_seed_defaults.py`：首页配置 `{ crop: '番茄苗', bed_count: 128 }`、3 款产品、12 个零件；迁移 `sitecontent/migrations/0003_homeconfig_growth_start_date.py` 新增 `HomeConfig.growth_start_date`（播种日期），默认值为本地当天减 17 天
  - 首页批次卡片「更改」：`GET/PUT /api/home-config/`，模型 `sitecontent.HomeConfig`（单例），保存苗种、监苗床数量（1–9999）与播种日期 `growth_start_date`（API 字段 `growthStartDate`，`YYYY-MM-DD`；不传 `growthStartDate` 时保留原值）
  - 首页「当前生长阶段」按 `growth_start_date` 与当天日期动态计算：从第 1 天起算，1/4/8/14/22 天分别进入播种/发芽/子叶期/真叶期/炼苗期，进度为 `min(100, round(天数 / 29 * 100))`；前端每 30 秒刷新日期，跨天自动推进。具备 `can_edit.home` 权限时可点「调整」，下拉选择阶段或直接输入当前天数（1–9999）；选择阶段会自动把天数设为该阶段起始日，保存时换算 `growthStartDate = 今天 - (天数 - 1)` 并 PUT，保存/刷新后仍保留。计算工具在 `frontend/src/utils/growthStage.js`
  - 产品页：`GET/POST /api/products/`、`GET/PUT/PATCH/DELETE /api/products/<key>/`，模型 `sitecontent.Product`，字段含名称、分类、图标、标签、简介、核心参数、亮点；产品仍不包含价格字段
  - 零件页：`GET/POST /api/parts/`、`GET/PUT/PATCH/DELETE /api/parts/<key>/`，模型 `sitecontent.Part`，字段含名称、型号、分类、图标、规格；零件仍不包含价格/库存/销售字段
  - 写接口要求已登录且为 staff 并具备对应模型的 add/change/delete 权限（首页需要 change），POST/PUT/DELETE 需要 CSRF Token（前端从 `csrftoken` cookie 读取并带 `X-CSRFToken`）；匿名访客为只读
  - 只有登录后台且具备权限时，页面才显示「更改」/新增/编辑/删除入口；保存后写入 SQLite，换浏览器或设备打开仍能看到；匿名访客只读
  - 旧版 localStorage 数据（`seedling-home-config`、`seedling-products-v1`、`seedling-parts-v1`）仅在后端仍为默认数据时一次性导入，成功/跳过状态记录在 `seedling-home-config-server-v1`、`seedling-products-server-v1`、`seedling-parts-server-v1`；此机制用于兼容，不再作为持久化存储
  - 后台管理菜单「网站内容」下可管理首页配置、产品、零件；首页配置为单例，仅允许保留一条
  - 多模态感知矩阵：模型 `sitecontent.SensorMatrixItem`，字段 `name`/`value`/`level`/`icon`/`state`/`tone`/`sort_order`；迁移 `sitecontent/migrations/0005_seed_sensor_matrix.py` 种子 6 条默认项；`GET /api/sensor-matrix/` 公开只读（按 `sort_order, id` 排序）；后台「网站内容 → 多模态感知矩阵」可新增、编辑、删除、排序并持久化；前端首页通过 `getSensorMatrix()` 读取并显示，加载/空数据/失败均有提示
- **控制日志与设备状态已改为后台持久化（`control` 应用）**：
  - 模型 `control.ControlLog`（类型 `auto`/`manual`/`warn`/`info`、内容、记录时间），迁移 `control/migrations/0002_seed_defaults.py` 首次写入 3 条演示日志
  - 接口：`GET /api/control/logs/?limit=8`（默认 8 条，范围 1–100）、`POST /api/control/logs/`（支持 `{ text, type }` 单条或 `{ items: [...] }` 批量，最多 10 条），返回 `{ ok, items, total }`，`items` 为最新优先，时间由后端 `created_at` 生成
  - 设备状态：模型 `control.DeviceState`（`device_key`/`name`/`is_on`/`updated_at`），迁移 `control/migrations/0004_seed_device_states.py` 种子 5 台设备（`light` 补光灯组、`fan` 循环风机 初始开启；`humid` 加湿泵、`fert` 水肥泵、`shade` 遮阳帘 初始关闭）
  - 设备接口：`GET /api/control/devices/` 返回 5 台设备状态；`PUT /api/control/devices/<device_key>/` 提交 `{ "on": true|false }`，在同一事务中保存设备状态并追加一条 `manual` 控制日志，返回 `{ ok, item, changed, log }`；状态未变化时幂等且不追加日志。设备接口与日志接口一样公开可操作、受 CSRF 保护；后台「控制中心」→「设备状态」只读查看
  - 控制页进入时读取日志与设备状态；切换设备成功后通过接口保存设备状态并追加类型为 `manual` 的日志，不再写死前端数据；环境数据与批次信息仍为前端演示，未持久化
  - 控制页固定为手动模式：已移除自动/手动切换开关、控制策略阈值滑块与下发策略按钮，仅保留手动设备开关
  - 控制日志写接口保持页面公开交互，不做 staff 限制，但校验 CSRF、文本非空/≤200 字、类型合法；后台「控制中心」→「控制日志」可查看（只读，无自定义 actions）
- **控制台与反馈联系方式**：控制页执行设备不显示功率；意见反馈页联系方式为邮箱 `war200810@qq.com`、热线 `185-4290-7944`、服务时间「全天」

## 验证清单

- 后端：`python manage.py check` 无报错；`python manage.py test` 通过；接口用 `Invoke-WebRequest http://127.0.0.1:8000/api/home/`、`/api/home-config/`（含 `growthStartDate`）、`/api/sensor-matrix/`、`/api/products/`、`/api/parts/`、`/api/control/logs/`、`/api/control/devices/`（含 `PUT /api/control/devices/<device_key>/`）验证
- 前端：`npm run build` 构建成功；访问 `http://127.0.0.1:5173/` 并确认 `/api/...` 代理返回 200；登录 `/admin/` 后验证编辑保存，退出登录后刷新确认数据仍在且编辑入口隐藏
- 修改模型后：`makemigrations`、`migrate` 均成功

## 已知限制与待办

- 生产部署尚未配置：Vue 构建产物（`frontend/dist/`）尚未由 Django 托管，需要配置静态文件/反向代理或前后端同源部署
- `DEBUG = True`、`SECRET_KEY` 为生成值、`ALLOWED_HOSTS = []`，上线前必须调整
- 控制页的控制日志（`control.ControlLog`）与五个执行设备的开关状态（`control.DeviceState`）已持久化；环境数据仍为前端演示内容，尚无真实传感器接入与完整控制后端 API；控制页为纯手动模式（无自动模式与策略联动）；首页苗种/苗床/生长阶段（播种日期）、多模态感知矩阵、产品、零件已写入 SQLite，但前台编辑入口仅对已登录且有权限的后台账号可见（匿名访客只读）；多模态感知矩阵在 Django 后台「网站内容 → 多模态感知矩阵」维护
- 当前尚无 `requirements.txt`
- Git 仓库已初始化在项目根目录（分支 `main`），`.gitignore` 已忽略 `.venv/`、`frontend/node_modules/`、`frontend/dist/`、`db.sqlite3`、`意见反馈.csv`、`logo/drafts/`、`.edge-profile/` 等本地运行/临时文件；`logo/` 根目录成品与 `logo/build/` 脚本/渲染模板已纳入版本控制
