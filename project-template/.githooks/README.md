# Java 暂存格式化钩子示例

[pre-commit](pre-commit) 在提交前格式化暂存 Java 快照，保护未暂存修改；[test_pre_commit.py](test_pre_commit.py) 在临时 Git 仓库中验证范围、失败和部分暂存行为。接入总入口见[项目模板](../README.md)。

## 当前前提

这份脚本是 **Gradle/Spotless 示例**，不是复制后即可用于任意项目的通用钩子。它目前匹配根模块、`generator/` 和 `tool-cli/` 下的 `src/<sourceSet>/java/`，调用：

```bash
bash ./gradlew :spotlessApply "-PspotlessFilesFile=$list" "-PspotlessSourceRoot=$sources" --console=plain
```

目标项目必须提供 Gradle wrapper，以及真正读取这两个参数的 Spotless 配置：NUL分隔的暂存路径清单和快照源目录。普通 Spotless 配置并不自动支持它们。本模板目录没有提供 wrapper、`gradle/spotless.gradle` 或 JVM 选择配置；复制前应检查目标实现。无用 import 清理和支持的 Java 语法由实际格式步骤、版本和 JVM 决定。

每次提交都会生成新的快照目录。如果目标项目使用 Spotless 的 Gradle 增量检查或构建缓存，应把当前快照目录也登记为 `spotlessJava` 的任务输入，例如 `inputs.property('spotlessSourceRoot', sourceRoot.absolutePath)`，其中 `sourceRoot` 为本次解析出的源码目录。真实格式化测试会用同一批原文触发两次提交，核对两次提交的文件树。

Maven 项目需改接自身的 Spotless 入口、源码路径及生成代码排除，不能为了使用钩子引入一套 Gradle。无 Java 的项目可不接入；已有 Husky 等门禁时保留已有链路，按需合并而非覆盖。

## 数据与失败边界

钩子处理暂存的新增、修改、复制和重命名 Java 文件。快照位于 `.tmp/spotless-stage.*`，目标项目应忽略 `.tmp/`。格式化成功后一次性更新索引并保留文件模式。格式化器失败时保留原索引，钩子退出时清理快照。强制终止可能留下临时目录。

钩子把格式化结果写入本次提交使用的索引，工作区保留原文和提交期间保存的编辑。格式化改变内容时，提交后的差异取决于提交方式。

- **普通提交**（`git commit`）使用已暂存的内容。提交成功后，索引中的文件与提交版本一致，运行 `git diff` 可查看工作区保留的差异。
- **按路径提交**（`git commit --only -- <文件>`，或直接给 `git commit` 指定文件路径）从工作区取所选文件的内容，交给临时索引提交。提交版本包含格式化结果，常规索引可能仍保留格式化前的内容。此时 `git diff --cached` 会显示一笔撤销本次格式化的差异，即使 `git diff` 为空。

按路径提交后，以 `src/main/java/A.java` 为例，先用 `git diff --cached -- src/main/java/A.java` 核对该文件。若全部差异都是刚才的反向格式变更，可执行 `git restore --source=HEAD --staged -- src/main/java/A.java`，只将该文件的索引对齐到提交版本。若同一文件还暂存了要保留的改动，改用 `git restore --patch --source=HEAD --staged -- src/main/java/A.java` 逐块选择。随后用 `git diff --cached` 核对下次提交的内容，用 `git diff` 检查工作区编辑。

这是格式化钩子，不提供编译、业务测试、提交标题、秘密扫描或远端分支保护。

## 提交、手动格式化与 CI 的检查范围

| 执行方式 | 输入和结果 |
|---|---|
| 本模板提交钩子 | 从本次提交使用的索引导出快照，格式化成功后更新该索引。提交完成后用 `git show HEAD -- <文件>` 查看实际提交的改动 |
| 手动格式化 | 格式化任务通常直接改工作区文件，可能涉及同一文件的未暂存编辑。执行前核对项目配置的模块和文件范围，执行后用 `git diff` 检查 |
| CI 格式检查（已配置时） | 核对流水线检出的提交和检查范围。按目标分支或基线检查变更文件时，检出历史须包含比较所需的提交。结果以该次流水线的检查任务为准 |

## 接入和启用

1. 复制本目录到目标仓库根目录 `.githooks/`；该目录位于 `files/` 之外，文件没有 `.template` 后缀。
2. 核对 `git config --show-origin --get core.hooksPath` 及现有钩子，合并有效规则。调整源码路径、生成目录排除和格式化入口，保留部分暂存保护。
3. 先在独立临时仓库验证失败、部分暂存、中文/空格路径及批量行为，再验证真实格式化器。
4. 确定采用后，在 Git Bash 中运行以下命令；已有其他钩子路径时应先合并，不直接覆盖：

```bash
chmod +x .githooks/pre-commit
git config --local core.hooksPath .githooks
git config --show-origin --get core.hooksPath
```

该配置只对本机检出生效，不随克隆传播。提交时保存 `pre-commit` 的可执行位；Windows 用户可在明确要暂存该文件时使用 `git add --chmod=+x .githooks/pre-commit`。工作区有脚本不等于钩子已启用。

## 验证命令

```bash
python .githooks/test_pre_commit.py
python .githooks/test_pre_commit.py --real
```

普通测试用格式化替身，不依赖 Gradle；`--real` 需要目标仓库具有匹配的 wrapper、`gradle/spotless.gradle` 及 JVM 配置。模板原目录缺少这些文件，不能宣称其真实格式化回归已通过。适配 Maven 或其他工具后，同步改造测试入口及断言。
