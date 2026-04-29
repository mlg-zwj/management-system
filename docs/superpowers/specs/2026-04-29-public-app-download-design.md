# 公共 App 安装包直链下载设计

## 背景

当前后端已经提供了 `/common/download` 这类下载接口，但这些接口需要登录态和 token 才能访问。

对于 Android APK 这类安装包，用户需要的是“无需登录、无需 token、浏览器可直接打开下载”的访问方式，便于：

- 手机浏览器直接下载
- 扫码后直接下载
- uni-app 客户端更新提示中直接使用下载地址
- 外部人员在未登录系统时也能下载安装包

当前项目中实际用于发布的 Android 安装包路径为：

- `ruoyi-fastapi-backend/vf_admin/download_path/app/android/__UNI__502F1B1__20260426095437.apk`

## 目标

将后端中的发布包目录 `vf_admin/download_path/app` 暴露为一个公开静态目录，使安装包可以通过浏览器直链访问，无需登录、无需 token。

## 范围

### 本次范围内

- 为后端中的 `vf_admin/download_path/app` 目录新增一个公开静态挂载
- 保持现有需要鉴权的下载能力不变
- 支持 `app/` 下 Android、iOS 发布资源的直接访问

### 本次范围外

- 不修改 `/common/download` 的鉴权逻辑
- 不新增一个新的“公开代理下载接口”
- 不调整上传流程
- 不新增安装包管理页面

## 设计结论

采用“公开静态目录挂载”的方式：

- 本地目录：`vf_admin/download_path/app`
- 对外路径前缀：`/app`

这样，位于：

- `management-system/ruoyi-fastapi-backend/vf_admin/download_path/app/android/__UNI__502F1B1__20260426095437.apk`

的文件，将可以通过以下地址访问：

- `http://<host>:9099/dev-api/app/android/__UNI__502F1B1__20260426095437.apk`

## 为什么采用这个方案

### 推荐方案：公开静态挂载

优点：

- 不需要 token
- 浏览器可直接下载
- 下载地址简单、稳定
- 与你当前已经使用的 `download_path/app/android` 文件位置一致
- 不影响 `/common/download` 现有安全边界

### 不采用方案：把 `/common/download` 改成公开

不采用原因：

- `/common/download` 面向的是 `vf_admin/download_path`
- 该目录未来可能包含非发布类文件
- 一旦改成公开，暴露范围会比 `app` 目录更大

### 不采用方案：新增公开代理下载接口

不采用原因：

- 需要额外增加 controller、参数校验和文件映射逻辑
- 对当前“安装包直链下载”的目标没有明显收益
- 相比静态挂载，复杂度更高

## 实现设计

### 静态挂载改动

当前后端已经有以下静态挂载：

- `/profile` -> `vf_admin/upload_path`

本次新增一个公开静态挂载：

- `/app` -> `vf_admin/download_path/app`

这个挂载必须是公开的，不能依赖登录鉴权。

### 路径解析

后端运行目录位于：

- `management-system/ruoyi-fastapi-backend`

公开安装包目录位于：

- `management-system/ruoyi-fastapi-backend/vf_admin/download_path/app`

因此挂载目录需要从后端项目根目录稳定解析到：

- `vf_admin/download_path/app`

实现时应使用明确、可解析的真实路径，避免依赖不稳定的当前工作目录行为。

### URL 形式

已知当前配置中：

- `APP_ROOT_PATH = /dev-api`
- 本次公开路径前缀为 `/app`

因此最终外部访问地址格式应为：

- `/dev-api/app/...`

例如：

- `/dev-api/app/android/__UNI__502F1B1__20260426095437.apk`

## 目录使用规则

- `vf_admin/download_path/app` 下只允许放公开发布资源
- 不应将业务导出文件、临时文件、内部附件放入该目录
- 推荐结构为：
  - `app/android/`
  - `app/ios/`

## 兼容性要求

本次改动不能影响以下已有能力：

- `/dev-api/profile/...`
- `/dev-api/common/download`
- `/dev-api/common/download/resource`

也就是说，本次只新增公开访问路径，不改变已有接口行为。

## 安全边界

本设计有意将 `vf_admin/download_path/app` 目录设置为公开可访问目录。

这样做是可接受的，原因是：

- 该目录用途明确，仅用于发布类安装包资源
- 相比公开 `vf_admin/download_path`，暴露范围更小、更可控
- 与“安装包需要公开下载链接”的业务目标一致

因此，项目组需要明确约定：

- 放进 `vf_admin/download_path/app` 的所有文件，都视为可被外部直接访问的公开资源

## 验证要求

实现完成后，需要确认以下几点：

1. 后端服务可以正常启动，新增挂载后无报错
2. 访问 `/dev-api/app/android/__UNI__502F1B1__20260426095437.apk` 时能正确返回 APK 文件
3. 现有 `/profile` 静态资源访问仍然正常
4. 现有 `/common/download` 仍然保持需要鉴权的行为，不受影响

## 最终结论

- 不修改 `/common/download` 的 token 要求
- 新增一个公开静态挂载，将 `vf_admin/download_path/app` 暴露为 `/app`
- 最终下载地址使用 `/dev-api/app/...`
- `app/` 目录仅用于存放可公开访问的发布资源
