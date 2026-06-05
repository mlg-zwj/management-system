# contract_toolkit 合同邮件分发与 DOCX 自动填充工具包

更新时间：2026-06-04

`contract_toolkit` 是一个可独立复用的 Python 工具包，无数据库依赖，可复制到其它 Python 项目中使用。

## 包含模块

| 文件 | 导出对象 | 作用 |
| --- | --- | --- |
| `email_sender.py` | `EmailSender` | SMTP 邮件发送，支持附件、HTML 模板、SSL/STARTTLS。 |
| `docx_filler.py` | `DocxFiller` | DOCX 模板自动填充，支持 `{{占位符}}` 和下划线填空两种格式。 |
| `pdf_converter.py` | `PdfConverter` | DOCX 转 PDF，优先使用 LibreOffice，必要时降级到 `docx2pdf`。 |

示例目录：

```text
examples/
  example_send_email.py
  example_fill_from_db.py
```

## 安装依赖

最小依赖：

```bash
pip install python-docx python-dotenv
```

如需 PDF 转换，可安装 LibreOffice：

```powershell
winget install TheDocumentFoundation.LibreOffice
```

Ubuntu/Debian：

```bash
sudo apt install libreoffice
```

如需使用 Windows Word 自动转换，可按需要安装：

```bash
pip install docx2pdf
```

## 快速使用

### 发送邮件

```python
from contract_toolkit import EmailSender

sender = EmailSender(
    host="smtp.163.com",
    port=465,
    user="your@163.com",
    password="your_auth_code",
    sender_name="公司名称",
)

result = sender.send(
    to="partner@example.com",
    subject="合同确认",
    html=sender.wrap_html("合同确认", "<p>请确认合同内容。</p>"),
    attachment_bytes=docx_bytes,
    attachment_name="合同.docx",
)

print(result)
```

返回结果示例：

```python
{"success": True, "smtp_message_id": "...", "error": None}
```

### 从 `.env` 读取 SMTP 配置

```python
from contract_toolkit import EmailSender

sender = EmailSender.from_env(".env")
```

`.env` 示例：

```text
SMTP_HOST=smtp.163.com
SMTP_PORT=465
SMTP_USER=your@163.com
SMTP_PASSWORD=your_auth_code
EMAIL_DEBUG=false
```

### 填充 DOCX 模板

```python
from contract_toolkit import DocxFiller

filler = DocxFiller("template.docx")

print(filler.placeholders)
print(filler.is_converted)

filled_bytes = filler.fill({
    "乙方名称": "ABC公司",
    "乙方地址": "上海市XX路1号",
    "合同期限_起始年": "2026",
})

filler.fill_to_file({
    "乙方名称": "ABC公司",
    "乙方地址": "上海市XX路1号",
}, "output/contract.docx")
```

### 从数据字典批量提取字段值

```python
from contract_toolkit import DocxFiller

db_row = {
    "company_name": "ABC公司",
    "address": "上海市XX路1号",
}

mapping = {
    "乙方名称": "company_name",
    "乙方地址": "address",
}

values = DocxFiller.build_values_from_dict(db_row, mapping)
```

结果：

```python
{
    "乙方名称": "ABC公司",
    "乙方地址": "上海市XX路1号",
}
```

### 转换 PDF

```python
from contract_toolkit import PdfConverter

print(PdfConverter.is_available())

pdf_path = PdfConverter.from_file("contract.docx", "output/")
pdf_bytes = PdfConverter.from_bytes(docx_bytes)
```

## 模板格式说明

工具包支持两种模板格式，并会自动识别。

### 格式 A：占位符格式

推荐新建模板时使用。

在 Word 文档中直接输入：

```text
{{乙方名称}}
{{合同期限}}
```

### 格式 B：下划线填空格式

用于兼容已有律师修订版或传统合同模板。

文档中使用连续下划线表示待填写位置：

```text
乙方名称：____________
```

工具会自动按顺序替换为预设占位符。原始模板文件不会被修改。

## 迁移到其它项目

1. 复制整个 `contract_toolkit/` 文件夹到目标项目。
2. 安装最小依赖：`pip install python-docx python-dotenv`。
3. 如需发邮件，配置 SMTP 地址、账号和授权码。
4. 如需转 PDF，安装 LibreOffice 或 `docx2pdf`。
5. 通过 `from contract_toolkit import EmailSender, DocxFiller, PdfConverter` 使用。

## 备注

- 工具包不依赖 FastAPI、SQLAlchemy、psycopg2 等框架或数据库库。
- `PdfConverter` 是否可用取决于当前机器是否安装了 LibreOffice 或可用的 `docx2pdf` 环境。
- 当前导出版本见 `contract_toolkit/__init__.py`：`__version__ = "1.0.0"`。
