# 通用项目约束模板

这套模板用于给已有项目或新项目建立AI协作约定。复制到目标仓库后，按真实目录、技术栈、接口和团队流程调整，即可作为项目工作入口使用。

模板不依赖教程外的业务文档，也不包含源项目的业务模块、身份字段、历史表、环境地址、专用工具类或固定人数与金额规则。技术机制需要目标项目真正具备，写进约定不能替代实现。

## 文件怎样使用

`files/`是待复制内容，文件均以 `.template` 结尾。复制到目标项目时保留相对目录，移除末尾 `.template`；复制前检查目标文件是否已经存在，不能直接覆盖其原有规则。

另提供可选的 [Java 暂存格式化钩子](.githooks/README.md)，位于本目录 `.githooks/`，没有 `.template` 后缀。当前是依赖专用 Gradle/Spotless 参数的示例，按目标构建工具适配并验证后再启用；完整前提、部分暂存保护和安装方式见该目录说明。

模板名有意不使用可直接生效的 `AGENTS.md`。在完成改造前，不让模板约束影响存放它的仓库。改名后的AGENTS是否自动读取取决于使用的AI工具；其余规范文件通过该入口引用，不应假定所有工具都会自动发现。

| 模板 | 在目标仓库中的位置 | 职责 |
|---|---|---|
| [AGENTS](files/AGENTS.md.template) | `AGENTS.md` | AI工作入口、阅读顺序、索引和全局边界 |
| [项目配置](files/project-profile.md.template) | `project-profile.md` | 真实技术栈、目录、命令、环境和团队决策 |
| [代码规范入口](files/code-style.md.template) | `code-style.md` | 简短通用原则及专题导航 |
| [数据访问](files/docs/engineering/sql-and-data-access.md.template)、[接口实现](files/docs/engineering/api-and-controller.md.template)、[测试](files/docs/engineering/testing.md.template)、[Review](files/docs/engineering/review.md.template) | `docs/engineering/` 下对应文件 | 按任务阅读；保留原目录层级并移除 `.template` 后缀 |
| [分支规范](files/branch-convention.md.template) | `branch-convention.md` | 工作流、分支、提交、PR及推送边界 |
| [仓库辅助目录](files/.github/README.md.template) | `.github/README.md` | 隐藏目录接入、工具引用及扩展边界 |
| [提交信息生成约定](files/.github/git-commit-instructions.md.template) | `.github/git-commit-instructions.md` | 按团队语言与暂存内容生成提交信息 |
| [可选 Java 提交钩子](.githooks/README.md) | `.githooks/` | 格式化暂存快照、保护部分暂存，附隔离回归；需适配实际构建工具 |
| [文档入口](files/docs/README.md.template) | `docs/README.md` | 规则、接口、数据与运维资料导航 |
| [注解与工具指南](files/docs/tools.md.template) | `docs/tools.md` | 框架、注解、转换和公共组件的实际能力与边界 |
| [文档规范](files/docs/documentation-standard.md.template) | `docs/documentation-standard.md` | 内容分工、命名、证据和维护方式 |
| [业务规则索引](files/docs/rules/README.md.template) | `docs/rules/README.md` | 登记真实业务域与规范入口 |
| [接口索引](files/docs/api/README.md.template) | `docs/api/README.md` | 接口领域与实现覆盖登记 |
| [接口约定](files/docs/api/00-api-conventions.md.template) | `docs/api/00-api-conventions.md` | 安全、类型、错误、分页、幂等和兼容 |
| [数据入口](files/docs/data/README.md.template) | `docs/data/README.md` | 结构、字段与血缘证据 |
| [表字典索引](files/docs/data/tables/README.md.template) | `docs/data/tables/README.md` | 已核验与待迁移结构登记 |
| [血缘索引](files/docs/data/lineage/README.md.template) | `docs/data/lineage/README.md` | 接口字段到事实来源的映射 |
| [业务规则正文](files/docs/templates/business-rule.md.template) | `docs/templates/business-rule.md` | 编写具体业务规范的骨架 |
| [接口契约正文](files/docs/templates/api-contract.md.template) | `docs/templates/api-contract.md` | 编写具体接口契约的骨架 |
| [表字典正文](files/docs/templates/table-dictionary.md.template) | `docs/templates/table-dictionary.md` | 编写表结构字典的骨架 |
| [字段血缘正文](files/docs/templates/field-lineage.md.template) | `docs/templates/field-lineage.md` | 编写字段来源映射的骨架 |
| [流程三件套正文](files/docs/templates/flow-data-scope.md.template) | `docs/templates/flow-data-scope.md` | 编写时序图、流程图及同编号节点数据访问表 |

不需要的视角可以删减，同时修正对应入口和路径。没有数据库的项目不保留虚构表字典；已有成熟文档布局的项目可以继续沿用原目录，不必为了套模板搬迁全部材料。

需要解释复杂读取、异步、批处理或跨服务执行链时，可直接要求“为这条链路做流程三件套”。适用范围与输出要求见[文档规范](files/docs/documentation-standard.md.template)，骨架中的图只演示组织方式，需按真实执行顺序、数据源和失败分支替换；没有数据库时可说明接口、缓存、文件或内存集合的访问范围。

数据库脚本默认采用 `scripts/sql/<yyyyMMdd>/<提交人>/<功能>/`，未发布功能按结构、必要数据处理、可选只读核验三份脚本组织，并要求完整中文表列注释。具体见[代码规范](files/docs/engineering/sql-and-data-access.md.template#数据库脚本与使用说明)；已有迁移工具或其他数据库语法时统一适配，提交人英文名登记到分支规范。

## 建议接入顺序

1. 先阅读[接入检查清单](adaptation-checklist.md)，确定是新建还是合并已有规则。
2. 检查目标仓库，不写业务代码、不执行发布或数据库命令，形成技术栈、目录、规范和工具的事实清单。
3. 复制需要的模板，移除后缀；已有文件逐条合并。用户只要求方案时，先给差异方案，不直接覆盖。
4. 填写 `project-profile.md`，替换 `{{UPPER_SNAKE_CASE}}` 占位项；按真实项目调整规范。无法核验的命令写为未配置，不能猜一个可执行命令。
5. 先填写代码与接口约定，核实 `docs/tools.md` 的能力登记，再整理文档索引，最后核对AGENTS入口。不要在多个文件维护互相冲突的同一条规则。
6. 做接入验证：路径、链接、占位符、规则一致性和命令来源检查；选择真实小任务验证AI是否遵守入口。命令的实际执行依赖任务授权与环境条件，静态核对不等于已经执行。

规范文本复制 `files/`中的内容，包含隐藏目录 `.github/`；选用 Java 提交钩子时，另行复制并适配本目录的 `.githooks/`。本目录README与检查清单是接入说明，不必成为目标项目的运行约束。保留 `docs/templates/`内的章节填空说明，正式文档使用前再填写。

`.github/`当前包含目录说明和提交信息生成约定。自定义指令文件需按目标工具实际能力配置引用；不会仅因放入该目录就自动成为Git钩子或CI检查。其他协作配置按目标项目需要补充。

## 通用原则和项目选择分开

| 保留的通用原则 | 需要按目标项目决定 |
|---|---|
| 先读约定、按证据工作、保留无关修改 | 代码与文档目录、层次及命名 |
| 需求、设计、实现和真实环境状态分开 | 语言、运行时、框架、数据库与组件版本 |
| 不伪造接口、结构、测试和上线结果 | 测试类型、任务路径、允许执行的环境 |
| 命令与副作用范围明确 | 是否允许全量构建、并行构建、自动提交 |
| 权限、身份和资源归属不能混用 | token机制、权限组合、租户作用域 |
| 数值、时间、空值及分页口径明确 | 响应壳、成功码、分页方式、JSON类型 |
| 幂等、事务、锁和恢复按完整链路审查 | ORM、锁组件、批量工具、消息与缓存机制 |
| 有关实现与测试一起评审 | 分支模型、主分支、PR要求和发布流程 |

不要把Java注解、MyBatis工具、TBase分片限制、特定测试基类或源项目的错误码直接搬到其他技术栈。确实使用相同技术时，从目标仓库核查后再加入条件性规范。

## 可以交给 AI 的接入指令

```text
将这套通用项目约束模板接入 [目标仓库]。

先只读检查真实技术栈、目录、构建配置、现有AGENTS及团队规范。
列出可沿用、需要替换、存在冲突和无法核验的内容。
如果已明确授权接入，可在保留现有有效规则的前提下完成文档合并；
如果本轮只要求评审，则先交付差异方案，不落地覆盖。

移除模板文件名的.template后缀，填写项目配置，替换必填占位项。
命令必须来自实际配置；不要安装依赖、改业务代码、连接数据库或部署。
缺失工具写明未配置，后续另行实现，不在规范中假称已经存在。
同步文件引用，检查链接和规则一致性，并报告仍需团队决定的项。
本轮不提交、不推送。
```

## 模板包含什么能力

本包提供规范文本、目录入口、文档骨架和可选的 Java 暂存格式化钩子示例。通用 Skill 另见同级指南的 [skills 目录](../skills/README.md)，不随规范模板自动安装。本模板不包含CI流水线、文档检查器、完整格式化构建配置、鉴权或数据库连接工具。钩子的构建入口、依赖及启用状态需按目标项目核验；项目配置中应登记实际能力，不能因为复制了脚本就宣称已生效。

模板维护与目标项目的正式接入是两项不同工作；本指南按独立项目维护，不自动提交、发布或修改其他项目。选择依据见[参考边界](../reference-baseline.md)。
