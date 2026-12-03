"""在临时 Git 仓库验证提交钩子；加 --real 时使用真实 Gradle/Spotless。"""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REAL = "--real" in sys.argv
if REAL:
    sys.argv.remove("--real")


class PreCommitTest(unittest.TestCase):
    def setUp(self):
        """每个用例使用独立仓库，不触碰开发者的暂存区和工作区。"""
        self.directory = tempfile.TemporaryDirectory(prefix="generic-hook-")
        self.root = Path(self.directory.name).resolve()
        if not self.root.is_relative_to(Path(tempfile.gettempdir()).resolve()):
            raise RuntimeError("测试目录必须位于系统临时目录内")
        self.addCleanup(self.directory.cleanup)
        self.git("init", "-q")
        self.git("config", "user.name", "Hook Test")
        self.git("config", "user.email", "hook-test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "core.hooksPath", ".githooks")
        self.write(".githooks/pre-commit", (ROOT / ".githooks/pre-commit").read_text(encoding="utf-8"))
        (self.root / ".githooks/pre-commit").chmod(0o755)
        self.write("gradlew", """#!/usr/bin/env bash
set -eu
echo called >> calls
for arg in "$@"; do
    case "$arg" in
        -PspotlessFilesFile=*) list=${arg#*=} ;;
        -PspotlessSourceRoot=*) sources=${arg#*=} ;;
    esac
done
while IFS= read -r -d '' path; do
    printf '\\n// formatted\\n' >> "$sources/$path"
    if [[ -f fail ]]; then exit 1; fi
done < "$list"
""")

    def write(self, name, content):
        """写入当前用例内的 UTF-8 文件，保留空格及中文路径。"""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")

    def git(self, *args, success=True):
        """通过真实 Git 提交触发钩子，并验证预期退出状态。"""
        result = subprocess.run(["git", *args], cwd=self.root, capture_output=True,
                                encoding="utf-8", errors="replace")
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_only_staged_java_is_formatted(self):
        """三模块已暂存 Java 被格式化，未暂存文件和其他暂存文件保持原样。"""
        paths = ["src/main/java/中文 空格/A.java", "generator/src/main/java/B.java",
                 "tool-cli/src/test/java/C.java"]
        for path in paths:
            self.write(path, "class A {}\n")
        self.write("src/main/java/Untouched.java", "class Untouched {}\n")
        self.write("note.txt", "note\n")
        self.git("add", "--", *paths, "note.txt")
        self.git("commit", "-qm", "test: 验证范围")
        for path in paths:
            self.assertIn("// formatted", self.git("show", "HEAD:" + path).stdout)
        self.assertEqual((self.root / "src/main/java/Untouched.java").read_text(), "class Untouched {}\n")
        self.assertEqual(self.git("show", "HEAD:note.txt").stdout, "note\n")
        self.assertFalse(list((self.root / ".tmp").glob("spotless-stage.*")))

    def test_partial_staging_only_formats_index(self):
        """部分暂存只格式化索引版本，工作区原文和其他未暂存文件逐字保留。"""
        path = "src/main/java/中文 空格/A.java"
        self.write(path, "class A {}\n")
        self.git("add", path)
        original = b"class A { int unstaged; }\r\n"
        (self.root / path).write_bytes(original)
        self.write("src/main/java/Other.java", "not valid Java yet\n")
        self.git("commit", "-qm", "test: 部分暂存")
        self.assertEqual(self.git("show", "HEAD:" + path).stdout, "class A {}\n\n// formatted\n")
        self.assertEqual((self.root / path).read_bytes(), original)
        self.assertEqual((self.root / "src/main/java/Other.java").read_text(), "not valid Java yet\n")
        self.assertEqual(self.git("diff", "--cached").stdout, "")
        self.assertFalse(list((self.root / ".tmp").glob("spotless-stage.*")))

    def test_formatter_failure_does_not_update_index(self):
        """格式化器修改快照后失败，暂存区与部分暂存工作区仍逐字保留。"""
        path = "src/main/java/A.java"
        self.write(path, "class A {}\n")
        self.write("fail", "")
        self.git("add", path)
        self.write(path, "class A { int unstaged; }\n")
        original = (self.root / path).read_bytes()
        self.git("commit", "-qm", "test: 格式化失败", success=False)
        self.assertEqual(self.git("show", ":" + path).stdout, "class A {}\n")
        self.assertEqual((self.root / path).read_bytes(), original)
        self.assertFalse(list((self.root / ".tmp").glob("spotless-stage.*")))

    def test_save_during_formatting_is_preserved(self):
        """模拟编辑器在格式化器运行期间保存已完全暂存的文件。"""
        path = "src/main/java/A.java"
        self.write(path, "class A {}\n")
        self.git("add", path)
        with (self.root / "gradlew").open("a", encoding="utf-8", newline="\n") as formatter:
            formatter.write("printf 'class A { int edited; }\\r\\n' > src/main/java/A.java\n")
        self.git("commit", "-qm", "test: 提交期间保存")
        self.assertEqual(self.git("show", "HEAD:" + path).stdout, "class A {}\n\n// formatted\n")
        self.assertEqual((self.root / path).read_bytes(), b"class A { int edited; }\r\n")

    def test_path_commit_restores_only_selected_index_entry(self):
        """按路径提交后，单独还原该文件的索引可保留其他暂存内容和工作区编辑。"""
        path = "src/main/java/A.java"
        self.write(path, "class A {}\n")
        self.git("add", path)
        self.git("-c", "core.hooksPath=disabled-hooks", "commit", "-qm", "test: 初始文件")

        selected = "class A { int selected; }\n"
        self.write(path, selected)
        self.write("note.txt", "pending\n")
        self.git("add", "note.txt")
        self.git("commit", "--only", "-qm", "test: 按路径提交", "--", path)

        self.assertEqual(self.git("show", "HEAD:" + path).stdout, selected + "\n// formatted\n")
        self.assertEqual(self.git("show", ":" + path).stdout, selected)
        self.assertEqual(self.git("diff", "--", path).stdout, "")
        self.assertCountEqual(self.git("diff", "--cached", "--name-only").stdout.splitlines(),
                              [path, "note.txt"])

        edited = b"class A { int newer; }\r\n"
        (self.root / path).write_bytes(edited)
        self.git("restore", "--source=HEAD", "--staged", "--", path)
        self.assertEqual(self.git("diff", "--cached", "--name-only").stdout.splitlines(), ["note.txt"])
        self.assertEqual(self.git("show", ":note.txt").stdout, "pending\n")
        self.assertEqual((self.root / path).read_bytes(), edited)

    def test_attributes_and_executable_mode_are_preserved(self):
        """索引更新按原路径归一化CRLF并保留可执行位，混合暂存互不串入。"""
        path = "src/main/java/A.java"
        other = "src/main/java/B.java"
        self.write(".gitattributes", "*.java text eol=crlf\n")
        self.write(path, "class A {}\n")
        self.write(other, "class B {}\n")
        self.git("add", ".gitattributes", path, other)
        self.git("update-index", "--chmod=+x", path)
        self.write(other, "class B { int unstaged; }\n")
        self.git("commit", "-qm", "test: 属性与混合暂存")
        self.assertTrue(self.git("ls-tree", "HEAD", "--", path).stdout.startswith("100755 "))
        self.assertNotIn("\r", subprocess.check_output(["git", "show", "HEAD:" + path], cwd=self.root).decode())
        self.assertNotIn("unstaged", self.git("show", "HEAD:" + other).stdout)
        self.assertEqual((self.root / other).read_text(), "class B { int unstaged; }\n")
        self.assertEqual((self.root / path).read_bytes(), b"class A {}\n")

    def test_non_java_commit_does_not_run_gradle(self):
        """只有文档变更时直接提交，不启动 Gradle。"""
        self.write("note.txt", "note\n")
        self.git("add", "note.txt")
        self.git("commit", "-qm", "test: 文档提交")
        self.assertFalse((self.root / "calls").exists())

    def test_deleted_java_does_not_run_gradle(self):
        """删除 Java 文件时不把已不存在的路径交给格式化器。"""
        path = "src/main/java/A.java"
        self.write(path, "class A {}\n")
        self.git("add", path)
        self.git("-c", "core.hooksPath=disabled-hooks", "commit", "-qm", "test: 初始文件")
        self.git("rm", path)
        self.git("commit", "-qm", "test: 删除文件")
        self.assertFalse((self.root / "calls").exists())

    def test_renamed_java_is_formatted(self):
        """重命名只格式化暂存的目标路径，支持空格。"""
        old = "src/main/java/A.java"
        new = "src/main/java/New Name.java"
        self.write(old, "class A {}\n")
        self.git("add", old)
        self.git("-c", "core.hooksPath=disabled-hooks", "commit", "-qm", "test: 初始文件")
        self.git("mv", old, new)
        self.git("commit", "-qm", "test: 重命名")
        self.assertIn("// formatted", self.git("show", "HEAD:" + new).stdout)

    def test_large_java_batch_uses_nul_pathspec(self):
        """批量路径超过Windows命令行上限时仍仅重新暂存清单内文件。"""
        package = "long_package_" + "p" * 84
        paths = [f"src/main/java/{package}/LongClass{index:04d}{'x' * 32}.java" for index in range(230)]
        self.assertGreater(sum(len(path) + 1 for path in paths), 32767)
        for path in paths:
            self.write(path, "class Example {}\n")
        self.write("src/main/java/Unstaged.java", "class Unstaged {}\n")
        targets = self.root / "stage-targets"
        targets.write_bytes("\0".join(paths).encode("utf-8") + b"\0")
        self.git("--literal-pathspecs", "add", "--pathspec-from-file=stage-targets", "--pathspec-file-nul")
        self.git("commit", "-qm", "test: 大批量路径暂存")
        staged = self.git("ls-tree", "-r", "--name-only", "HEAD").stdout.splitlines()
        self.assertCountEqual(staged, paths)
        for path in (paths[0], paths[-1]):
            self.assertIn("// formatted", self.git("show", "HEAD:" + path).stdout)
        self.assertEqual((self.root / "src/main/java/Unstaged.java").read_text(), "class Unstaged {}\n")
        self.assertFalse(list((self.root / ".tmp").glob("spotless-stage.*")))

    @unittest.skipUnless(REAL, "使用 --real 验证真实格式化器")
    def test_real_formatter_removes_unused_imports_and_is_idempotent(self):
        """真实提交支持Java 21守卫模式、清理import、保留排版，且第二轮格式检查幂等。"""
        shutil.copy2(ROOT / "gradlew", self.root / "gradlew")
        shutil.copy2(ROOT / "gradlew.bat", self.root / "gradlew.bat")
        shutil.copytree(ROOT / "gradle", self.root / "gradle", dirs_exist_ok=True)
        self.write("settings.gradle", "rootProject.name = 'format-hook-test'\n")
        self.write("build.gradle", """plugins { id 'com.diffplug.spotless' version '7.0.4' }
repositories { mavenCentral() }
apply from: 'gradle/spotless.gradle'
""")
        paths = ["src/main/java/中文 空格/A.java", "generator/src/main/java/B.java",
                 "tool-cli/src/test/java/C.java"]
        source = """import java.util.Set;
import java.util.List;
import java.util.Objects;
/** 中文说明：保留原始业务口径。 */
record Example(List<String> names){public int count(){return names.size();}
public List<String> clean(
        List<String> values,
        boolean all
) {
    return values.stream()
            .map(String::trim)
            .filter(String::isEmpty)
            .toList();
}
public int guarded(Object value) {
    return switch (value) {
        case String text when Objects.nonNull(text) && !text.isEmpty() -> text.length();
        default -> 0;
    };
}
enum State { CREATE(0, "创建订单"), UPDATE(1, "更新项目"), END(2, "结束服务");
private final int code; private final String description;
State(int code, String description){this.code=code;this.description=description;}}
}
"""
        for path in paths:
            self.write(path, source)
        file_list = self.root / "targets"
        file_list.write_bytes("\0".join(paths).encode("utf-8") + b"\0")
        wrapper = self.root / ("gradlew.bat" if os.name == "nt" else "gradlew")
        wrapper.chmod(0o755)
        legacy_java = os.environ.get("SPOTLESS_LEGACY_JAVA_HOME")
        if legacy_java:
            # 用修复前的同一格式步骤生成Java 17失败缓存，再验证切回Java 21无需强制重跑。
            config_path = self.root / "gradle/spotless.gradle"
            fixed_config = config_path.read_text(encoding="utf-8")
            criteria_path = self.root / "gradle/gradle-daemon-jvm.properties"
            fixed_criteria = criteria_path.read_text(encoding="utf-8")
            legacy_config, separator, _ = fixed_config.partition("// 无用import解析使用运行Gradle的javac；")
            self.assertTrue(separator, "回归夹具必须保留修复前的格式步骤")
            self.write("gradle/spotless.gradle", legacy_config)
            criteria_path.unlink()
            legacy_env = dict(os.environ, JAVA_HOME=legacy_java)
            legacy = subprocess.run([str(wrapper), ":spotlessApply", "-PspotlessFilesFile=targets",
                                     "--no-daemon", "--console=plain"], cwd=self.root, env=legacy_env,
                                    capture_output=True, encoding="utf-8", errors="replace")
            self.assertNotEqual(legacy.returncode, 0, legacy.stdout + legacy.stderr)
            self.assertIn("removeUnusedImports", legacy.stdout + legacy.stderr)
            self.write("gradle/spotless.gradle", fixed_config)
            self.write("gradle/gradle-daemon-jvm.properties", fixed_criteria)
        partial = "src/main/java/Partial.java"
        self.write(partial, source)
        self.git("add", "--", *paths, partial)
        unfinished = source.replace("return names.size();", "return Set.copyOf(names).size();")
        self.write(partial, unfinished)
        self.git("commit", "-qm", "test: 真实格式化")
        self.assertEqual((self.root / partial).read_text(encoding="utf-8"), unfinished)
        for path in [*paths, partial]:
            formatted = self.git("show", "HEAD:" + path).stdout
            self.assertNotIn("import java.util.Set;", formatted)
            self.assertIn("import java.util.List;", formatted)
            self.assertIn("import java.util.Objects;", formatted)
            self.assertIn("case String text when Objects.nonNull(text) && !text.isEmpty() -> text.length();", formatted)
            self.assertIn("/** 中文说明：保留原始业务口径。 */", formatted)
            self.assertIn("    public int count()", formatted)
            self.assertIn('        CREATE(0, "创建订单"),\n', formatted)
            self.assertIn('        UPDATE(1, "更新项目"),\n', formatted)
            self.assertIn('        END(2, "结束服务");\n', formatted)
            self.assertRegex(formatted, r'clean\(\s*\n\s*List<String> values,\s*\n\s*boolean all\) \{\n')
            self.assertRegex(formatted, r'values\.stream\(\)\s*\n\s*\.map\(String::trim\)'
                                       r'\s*\n\s*\.filter\(String::isEmpty\)\s*\n\s*\.toList\(\)')
        # 同一批原文再次暂存，应在新的快照目录重新格式化，得到相同的提交内容。
        first_tree = self.git("rev-parse", "HEAD^{tree}").stdout
        for path in [*paths, partial]:
            self.write(path, source)
        self.git("add", "--", *paths, partial)
        self.write(partial, unfinished)
        self.git("commit", "--allow-empty", "-qm", "test: 重复快照格式化")
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}").stdout, first_tree)
        self.assertEqual((self.root / partial).read_text(encoding="utf-8"), unfinished)
        self.assertEqual(self.git("diff", "--cached").stdout, "")
        self.assertFalse(list((self.root / ".tmp").glob("spotless-stage.*")))
        # 从提交后的索引导出格式化结果，校验时不使用仍保留原文的工作区。
        self.git("checkout-index", "--prefix=verified/", "--", *paths)
        result = subprocess.run([str(wrapper), ":spotlessCheck", "-PspotlessFilesFile=targets",
                                 "-PspotlessSourceRoot=verified",
                                 "--no-daemon", "--console=plain"], cwd=self.root, capture_output=True,
                                encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
