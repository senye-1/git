# agent.md — 企业官网项目开发指南

本文件面向 AI 编码代理和开发者，说明本项目的结构、技术栈、运行方式与开发约定。

## 项目概览

企业官网项目，采用前后端分离架构：

- **后端**：Django 6.1.4（Python 3.12.10），项目包 `website`，业务应用 `core`
- **后台管理**：Django Admin + Simple UI（`django-simpleui 2026.1.13`），默认中文界面
- **前端**：Vue 3.5 + Vue Router 5.6 + Vite 8（位于 `frontend/`），Node.js v26.15.0 + npm
- **数据库**：SQLite（`db.sqlite3`）
- **接口前缀**：`/api/`；前台已完全由 Vue 单页应用承担，Django 仅保留 `/admin/` 与 `/api/`

## 目录结构

```
D:\企业官网\
├─ .venv\                  Python 3.12 虚拟环境（不提交）
├─ manage.py               Django 管理入口
├─ db.sqlite3              开发数据库
├─ website\                Django 配置：settings.py / urls.py / wsgi.py / asgi.py
├─ core\                   业务应用：views.py / urls.py / models.py / admin.py / migrations\ / templates\
├─ frontend\               Vue 3 前端工程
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

## 常用命令

```powershell
# 后端
. .\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py shell -c "from django.contrib.auth import get_user_model; print(get_user_model().objects.count())"

# 前端（在 frontend 目录）
npm run build
npm run preview
```

Python 依赖安装：先激活 `.venv`，再执行 `python -m pip install <包>`。当前尚无 `requirements.txt`。

## 开发约定

- **新增 API**：在 `core/views.py` 编写视图（JSON 接口优先使用 `JsonResponse` / DRF），在 `core/urls.py` 注册路由；所有 `core` 路由自动挂在 `/api/` 前缀下
- **前端调用 API**：使用相对路径 `/api/...`（例如 `fetch('/api/home/')`），开发环境经 Vite 代理访问后端
- **新增页面**：在 `frontend/src/views/` 新建视图组件，在 `frontend/src/router/index.js` 用懒加载注册路由，并在 `frontend/src/App.vue` 的导航中添加入口
- **界面语言**：全站中文；`LANGUAGE_CODE = 'zh-hans'`、`TIME_ZONE = 'Asia/Shanghai'`
- **Simple UI**：`'simpleui'` 必须位于 `INSTALLED_APPS` 中 `'django.contrib.admin'` 之前，负责后台主题与中文默认界面
- **前后端职责**：不要在 Django 中恢复模板首页/前端页面；Django 只提供 API 与后台，前台页面全部写在 Vue 中
- **模型变更**：修改 `core/models.py` 后必须执行 `makemigrations` 与 `migrate`，并同步在 `core/admin.py` 注册
- **意见反馈**：`core.models.Feedback` 对应 SQLite 表 `yi-jian`，提交接口为 `POST /api/feedback/`；每次新增、修改、删除后由 `core/signals.py` 自动刷新项目根目录的 `意见反馈.csv`（UTF-8 BOM，WPS 可直接打开）
- **后台「反馈表单」菜单**：一级菜单名来自 `core/apps.py` 的 `CoreConfig.verbose_name = '反馈表单'`；二级菜单「反馈列表」= `FeedbackAdmin`（实时查询 `yi-jian` 表），「数据概览」= 代理模型 `FeedbackOverview`（`proxy = True`，不建新表），其 `changelist_view` 渲染 `core/templates/admin/core/feedback_overview.html`，统计与明细均来自 `Feedback.objects` 的真实数据。新增/删除模型后需刷新后台；新建模板目录后若模板找不到，重载/重启 runserver 以刷新模板目录缓存
- **界面样式**：全站采用蓝白配色，统一使用 `frontend/src/assets/main.css` 中的 CSS 变量（`--accent`、`--accent-2`、`--accent-3`、`--bg`、`--text`、`--heading`、`--muted`、`--line` 等）与通用类；动画保持轻量，`animation`/`transition` 时长约 0.1–0.6s，卡片入场延迟 ≤250ms
- **产品与零件展示**：产品页仅展示 3 款产品（多模态苗情监测站、SeedlingAI 分析平台、智慧育苗整体方案），不显示价格；零件页仅展示平台硬件组成与规格，不显示价格、库存状态，也不提供采购/咨询入口，文案说明零件不单独对外销售
- **前端本地可编辑数据（纯前端，不依赖后端）**：
  - 首页批次卡片「更改」可修改当前苗种与在监苗床数量，持久化到 `localStorage` 键 `seedling-home-config`（`{ crop, bedCount }`），并同步首页统计首卡数字
  - 产品页支持搜索、新增、编辑、删除产品，持久化键 `seedling-products-v1`；产品仍不包含价格字段
  - 零件页支持搜索/分类筛选、新增、编辑、删除零件，持久化键 `seedling-parts-v1`；零件仍不包含价格/库存/销售字段
  - 上述修改仅在当前浏览器生效；数据为空数组时页面展示空状态，不自动恢复默认数据，如需恢复可清除对应 `localStorage` 键
- **控制台与反馈联系方式**：控制页执行设备不显示功率；意见反馈页联系方式为邮箱 `war200810@qq.com`、热线 `185-4290-7944`、服务时间「全天」

## 验证清单

- 后端：`python manage.py check` 无报错；接口用 `Invoke-WebRequest http://127.0.0.1:8000/api/home/` 验证
- 前端：`npm run build` 构建成功；访问 `http://127.0.0.1:5173/` 并确认 `/api/...` 代理返回 200
- 修改模型后：`makemigrations`、`migrate` 均成功

## 已知限制与待办

- 生产部署尚未配置：Vue 构建产物（`frontend/dist/`）尚未由 Django 托管，需要配置静态文件/反向代理或前后端同源部署
- `DEBUG = True`、`SECRET_KEY` 为生成值、`ALLOWED_HOSTS = []`，上线前必须调整
- 除意见反馈（`yi-jian` 表、`POST /api/feedback/`）外，其余业务数据（产品、零件、控制等）仍为前端演示数据，尚无对应后端模型与 API；首页苗种/苗床、产品、零件的新增与修改仅保存在浏览器 `localStorage`，不跨设备、不写入 SQLite
- 当前尚无 `requirements.txt`
- Git 仓库已初始化在项目根目录（分支 `main`），`.gitignore` 已忽略 `.venv/`、`frontend/node_modules/`、`frontend/dist/`、`db.sqlite3`、`意见反馈.csv`、`logo/drafts/`、`.edge-profile/` 等本地运行/临时文件；`logo/` 根目录成品与 `logo/build/` 脚本/渲染模板已纳入版本控制
