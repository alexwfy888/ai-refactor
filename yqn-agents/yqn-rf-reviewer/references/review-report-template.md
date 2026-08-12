# 校验报告模板 — verify-report.md

```markdown
# 重构规范校验报告 — <项目名>
校验时间 / 范围（单元数：page X + dialog Y / 去重后真实接口数 N）

## 一、逐单元校验与修正

### 单元 <slug>（kind: page/linked-page/dialog）
- 格式符合性: <标准文件齐全？各文档章节/表头/新增字段是否合模板（format-checklist）：合格 / 已修正项 / format:🔴 待办>
- 契约 vs 运行时: <本单元每个真实 URL（按 doc_path 找本地/全局 apis）: match / conflict / missing>
- 交互链路 vs 代码: <runtime-only / source-only 清单>
- 接口覆盖: <dynamic 命中接口 N，test-cases 覆盖 M>
- 置信度复核: <原标注 → 校正后（理由）列表>
- 已修正文档: <据运行时改了哪些文件的哪些点>
- shared-conflict 上报: <本单元样本与 owner 文档不一致的 shared 接口，留第二段裁决>
- 本单元 🔴: <清单>

（每单元一节，可并行产出后汇总）

## 二、轻量全局对账（只读摘要级）

### 去重完整性（按 endpoint_registry）
| 接口 key | scope | owner_slug | doc_path 是否已产出 | 结论 |
|---|---|---|---|---|
> 缺失（owner 失败未产）→ 🔴

### shared 接口冲突裁决
- <接口 key>: <页面A 样本 vs 页面B 样本> → 判定（owner 文档修正 / 多页行为差异分情况说明），定稿 `apis/<接口>.md`

### source-only 接口去重
- <接口 key>: 被 <单元清单> 各自产出 → 合并去重（保留信息最全；多页共用移至全局 `apis/`，其余按名引用）

### 跨页表/枚举冲突
- <表/字段/枚举>: <单元A 说... vs 单元B 说...> → 🔴

### 全局覆盖度
- 单元: N 完成 / M（page A + dialog B）
- 置信度占比: 🟢 X% / 🟡 Y% / 🔴 Z%
- 未覆盖接口（无 test-case）: [...]
- 功能入口覆盖(R7): X 单元源码入口已采全 / Y 单元 `needs-recapture` 待补（源码有、运行时未采到的按钮/动作/入口，含列表行依赖 R5）

### 全局产物
- 全局共用接口 `apis/`: <篇数>；`tables-global.md` / `enums-global.md` / `dependencies-global.md`: 已产出 / 缺口

### 格式符合性（对照 format-checklist）
- 单元文档: <合格单元数 / 总数；不合格清单：单元→缺的章节/错的表头/残留占位>
- 全局文档: <tables-global / enums-global / dependencies-global / index：合格 / 已修正项>
- 仍未修正(format:🔴): <清单 / 无>

### 第三方依赖检查（后端）
- 剔除的本项目内部调用（误列为依赖）: <如 `VideoCameraManager` @ nas-camera-import.md → 已删除>
- 缺 Maven 坐标已补全 / 仍缺(🟡): <清单>
- 前端依赖误入 → 已移除: <清单 / 无>
- `tables.md` 误把外部调用当表 → 已删除并归位: <清单 / 无>

### 条件补采：造不出数据的项（告知用户）
| 单元 | target | 触发条件 | 试过的满足方式 | 为何造不出 |
|---|---|---|---|---|
> 这些 gated UI 未拿到运行时截图，相关结论保持 🟡/🔴，需用户提供数据或人工确认。

### 待确认推断清单（交付前由编排器逐条问用户）
| id | 单元 | category | 推断结论(statement) | 证据来源 | 影响文档 |
|---|---|---|---|---|---|
> 对应 `state.json.pending_confirmations`；`category`=`needs-recapture`（功能缺口，尤其列表行依赖空态——应先回 recapture 补采、非问用户）/ `needs-user-confirm`（🟡 推断 / 未解冲突 / 确属无法造数的 data-unavailable，逐条问用户）。用户确认后回写文档、升级/修正标注。

## 三、关键缺口清单（需人工 / ops / runtime 兜底）
| 位置 | 问题 | 类型(缺口/冲突/阻塞/data-unavailable) | 建议兜底方式 |
|---|---|---|---|

## 四、结论
- 可交付 / 需补充（列出阻塞项 + 待用户确认项数）
```

## 写回 index.md（只更新这几节）

- "接口总览"：填去重后接口数（shared/exclusive/external 拆分）+ 全局 `apis/` 篇数。
- "全局产物"：标注 `apis/`/`tables-global`/`enums-global`/`dependencies-global` 已产出 / 缺口。
- "覆盖度"：填单元完成数（page+dialog）+ 🟢/🟡/🔴 占比 + 未覆盖接口。
- "关键缺口与冲突"：同步本报告第三节。

第4步可据运行时**修正第3步产物文档**，但绝不改被分析项目源码。
