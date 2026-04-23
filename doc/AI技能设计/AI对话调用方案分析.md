当前项目的 AI 对话接口已经是现成的，别的项目可以调，但要按“本系统接口协议”来接，不是 OpenAI 兼容格式。

**现有 AI 对话接口**
后端统一挂在 `/ai/chat`，且整个控制器都要求登录态 JWT。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L27)

- `POST /dev-api/ai/chat/send` 发送对话，流式返回。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L35)
- `POST /dev-api/ai/chat/attachment/upload` 上传 AI 对话附件。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L55)
- `GET /dev-api/ai/chat/config` 获取当前用户 AI 配置。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L69)
- `PUT /dev-api/ai/chat/config` 保存当前用户 AI 配置。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L86)
- `GET /dev-api/ai/chat/session/list` 会话列表。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L125)
- `GET /dev-api/ai/chat/session/{sessionId}` 会话详情和消息历史。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L158)
- `DELETE /dev-api/ai/chat/session/{sessionId}` 删除会话。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L141)
- `DELETE /dev-api/ai/chat/session/{sessionId}/message/{messageId}` 删除某轮消息。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L174)
- `POST /dev-api/ai/chat/session/{sessionId}/interaction/complete` 提交交互式卡片/动作完成结果。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L105)
- `POST /dev-api/ai/chat/cancel` 取消当前运行。[ai_chat_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_chat_controller.py#L192)

补充两个辅助接口，外部项目通常也会用到：

- `GET /dev-api/ai/model/all` 获取可用模型列表，拿 `modelId`。[ai_model_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_model_controller.py#L52)
- `GET /dev-api/ai/skill/all` 获取可用技能列表，拿 `skillCode`。[ai_skill_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/controller/ai_skill_controller.py#L48)

**发送接口的请求格式**
请求体模型在这里定义了：[ai_chat_vo.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/entity/vo/ai_chat_vo.py#L8)

核心字段是：

- `sessionId`：可空，空时新建会话
- `modelId`：必填
- `message`：必填
- `skillCode`：可选
- `isReasoning`：可选
- `images`：可选
- `attachmentPaths`：可选

其中附件不是直接传文件路径随便读，后端只允许读取项目 `input` 目录内的文件；上传接口会返回 `localPath`，前端就是把这个 `localPath` 填进 `attachmentPaths` 再发对话。[ai_chat_service.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py#L134) [ai_chat_service.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py#L353)

**返回协议**
虽然接口声明成 `text/event-stream`，但实际不是标准 SSE 的 `data:` 格式，而是“每行一个 JSON”。后端流里会依次吐这些类型：[ai_chat_service.py](/d:/management-system/ruoyi-fastapi-backend/module_ai/service/ai_chat_service.py#L1045)

- `meta`
- `run_info`
- `content`
- `reasoning`
- `interaction`
- `ui_actions`
- `metrics`
- `error`

前端就是 `fetch` 后按换行切开，再 `JSON.parse(line)` 处理的。[index.vue](/d:/management-system/ruoyi-fastapi-frontend/src/views/ai/chat/index.vue#L2205) [index.vue](/d:/management-system/ruoyi-fastapi-frontend/src/views/ai/chat/index.vue#L2295)

**别的项目能不能调**
能，实现上分两种：

- 服务端调用：可以，最稳。先登录拿 token，再调用 `/dev-api/ai/model/all` 和 `/dev-api/ai/chat/send`。
- 浏览器前端直接跨域调用：理论可以，但当前默认 CORS 不是开放的，得额外配允许源；配置默认值是空字符串。[login_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_admin/controller/login_controller.py#L26) [login_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_admin/controller/login_controller.py#L84) [cors_middleware.py](/d:/management-system/ruoyi-fastapi-backend/middlewares/cors_middleware.py#L15) [env.py](/d:/management-system/ruoyi-fastapi-backend/config/env.py#L25)

另外要注意：

- 所有这些接口都依赖 `Bearer token`，前端也是这么传的。[request.js](/d:/management-system/ruoyi-fastapi-frontend/src/utils/request.js#L32)
- 根路径当前配置是 `/dev-api`，端口是 `9099`。[.env.dev](/d:/management-system/ruoyi-fastapi-backend/.env.dev#L7) [.env.dev](/d:/management-system/ruoyi-fastapi-backend/.env.dev#L11)
- 登录不是 JSON，而是表单登录，`username/password` 为主，另外可能带 `code/uuid/login_info`。[login_service.py](/d:/management-system/ruoyi-fastapi-backend/module_admin/service/login_service.py#L36)

如果你愿意，我下一步可以直接帮你整理一份“外部项目接这个 AI 对话”的最小调用文档，顺手给你一份 `Python` 或 `JavaScript` 的可运行示例。
