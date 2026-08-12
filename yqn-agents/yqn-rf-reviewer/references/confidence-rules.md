# 置信度判定规则（校验口径）

全流程统一三档。第4步以此**复核**第3步标注是否合理，宁可保守降级，不可虚高。

## 🟢 已确认

同时满足：
- 有**确定性来源**：低代码 `processDefine.json` / `schema-list` / `describe-method`，或 Java 调用链命中 Controller→Service→Mapper，或前端路由表/schema 配置直接命中。
- 且有**运行时实证一致**：第2步 `dynamic.md` 的真实 req/resp / 操作结果与代码描述一致。

只要"代码命中但运行时未验证"，最多 🟡。

## 🟡 推断

满足任一：
- 仅靠业务关键词/命名约定/模式推断，未被确定性脚本确认。
- 仅单方证据：只有代码、或只有运行时，另一方缺失。
- 路径拆段、反射、动态代理导致链路只能推断。

## 🔴 缺口 / 冲突

满足任一：
- 本地静态信息不足（如低代码 URL→流程映射只在 ops 平台可查、Mapper XML 缺失、schema_root 缺失）。
- 被阻塞：登录/权限/MFA/数据缺失导致第2步没采到。
- **契约与运行时冲突未解**：字段类型/结构/行为不一致，修正后仍无法协调。
- 子代理失败、该单元未产出（owner 单元失败 → 其负责的 shared `apis/` 缺失）。

## 校验常见降级/修正触发

| 现象 | 应判/动作 |
|---|---|
| 第3步标 🟢 但 `dynamic.md` 无对应运行时证据 | 降 🟡 |
| `dynamic.md` 第5节某操作触发的接口在 `requirements.md` 找不到映射、或映射的 `doc_path` 无文档 | 补/标 🔴 missing |
| `shared` 接口本单元真实样本与 owner 文档不一致 | 记 `shared-conflict`，留第二段裁决（勿静默改 owner） |
| source-only 接口被多单元各自产同 `key` 文档 | 第二段合并去重 |
| `apis/*.md` 契约字段与 `dynamic.md` 真实样本类型不符 | **据运行时修正该 `apis/*.md`** + 标差异 |
| `dynamic.md` 命中的接口未进 `test-cases` | 记 🔴 覆盖缺口（不一定降接口置信度）|
| 文档缺必有章节/表头列与模板不符（见 `format-checklist.md`） | 记 `format:🔴`、就地补齐/改表头 |
| 残留 `<占位>`、"有才出现"段空写"无"、占位样例行未删 | 记 `format:🟡`、就地清理 |
| `tables.md` 混入外部调用、`requirements` 输入堆后端参数名、出现 Gherkin | 记 `format:🔴`、删除并归位 |
| 源码有某功能入口（按钮/动作/Tab/区域）但运行时未采到、又没登记补采项 | 🔴 blocking 覆盖缺口、归 `needs-recapture`，回报编排器走流程补采（R7，**不当 🟡 推断、不只进用户确认**） |
| 列表/表格单元行操作/行跳转/批量可用态因空数据未采到 | 🔴 blocking 缺口、归 `needs-recapture`，回报编排器补采（**不当 🟡 推断、不只进用户确认**），见 `yqn-rf-analyze` 技能下的 `references/shared-rules.md` R5（R7 列表特例） |

## 报告中的标注

每条校验结论给：`原标注 → 校正后（理由）`，例如：
`getList 字段 total：🟢 → 🟡（仅后端 schema，dynamic.md 无真实样本验证）`
