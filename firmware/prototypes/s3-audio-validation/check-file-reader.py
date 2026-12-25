"""Compile the exact GMF read function with injected fread/ferror results.

This is a host source regression check, not a board/SD/audio test.
"""
import argparse
import pathlib
import shutil
import subprocess

HARNESS = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct { size_t lengths[2]; int errors[2]; unsigned call; int error; } fake_file;
typedef struct { fake_file *file; } file_io_stream_t;
typedef struct { unsigned char *buf; size_t valid_size; bool is_done; } esp_gmf_payload_t;
typedef void *esp_gmf_io_handle_t;
typedef int esp_gmf_err_io_t;
#define ESP_GMF_IO_OK 0
#define ESP_GMF_IO_FAIL -1
#define ESP_LOGD(...) ((void)0)
#define ESP_LOGI(...) ((void)0)
#define ESP_LOGE(...) ((void)0)
static size_t injected_fread(void *buf, size_t width, size_t wanted, fake_file *file) {
    (void)width;
    if (file->call >= 2) return 0;
    unsigned call = file->call++;
    size_t count = file->lengths[call];
    if (count > wanted) count = wanted;
    memset(buf, 42, count);
    file->error |= file->errors[call];
    return count;
}
static int injected_ferror(fake_file *file) { return file->error; }
#define fread injected_fread
#define ferror injected_ferror
/* ACTUAL_FUNCTION */
#undef fread
#undef ferror
static unsigned failed;
static void check(const char *name, size_t first, int error1, size_t second, int error2,
                  int expected, bool done, size_t valid) {
    fake_file file = { .lengths={first, second}, .errors={error1, error2} };
    file_io_stream_t io = { .file=&file };
    unsigned char buf[8];
    esp_gmf_payload_t block = { .buf=buf };
    int result = _file_acquire_read(&io, &block, sizeof(buf), 0);
    bool ok = result == expected && block.is_done == done &&
              (expected == ESP_GMF_IO_FAIL || block.valid_size == valid);
    printf("%s %s result=%d done=%d valid=%lu\n", ok ? "PASS" : "FAIL", name,
           result, block.is_done, (unsigned long)block.valid_size);
    failed += !ok;
}
int main(void) {
    check("full_read", 8,0,0,0, ESP_GMF_IO_OK,false,8);
    check("empty_eof", 0,0,0,0, ESP_GMF_IO_OK,true,0);
    check("tail_eof", 4,0,0,0, ESP_GMF_IO_OK,true,4);
    check("partial_then_data", 4,0,4,0, ESP_GMF_IO_OK,false,8);
    check("first_read_error", 0,1,0,0, ESP_GMF_IO_FAIL,false,0);
    check("first_partial_error", 4,1,0,0, ESP_GMF_IO_FAIL,false,0);
    check("second_zero_error", 4,0,0,1, ESP_GMF_IO_FAIL,false,0);
    check("second_partial_error", 4,0,2,1, ESP_GMF_IO_FAIL,false,0);
    printf("SUMMARY failed=%u total=8\n", failed);
    return failed ? 1 : 0;
}
'''


def function_text(path):
    source = path.read_text(encoding="utf-8")
    start = source.index("static esp_gmf_err_io_t _file_acquire_read(")
    brace = source.index("{", start)
    depth = 1
    end = brace + 1
    while depth:
        if source[end] == "{":
            depth += 1
        elif source[end] == "}":
            depth -= 1
        end += 1
    return source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=pathlib.Path, required=True)
    args = parser.parse_args()
    project = pathlib.Path(__file__).resolve().parents[3]
    prototype = project / "firmware/prototypes/s3-audio-board"
    gcc = shutil.which("gcc")
    if not gcc:
        parser.error("A host GCC compiler is required.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    sources = {
        "upstream": prototype / "managed_components/espressif__gmf_io/esp_gmf_io_file.c",
        "patched": prototype / "vendor/esp_gmf_io_file.c",
    }
    statuses = {}
    for name, source in sources.items():
        c_file = args.output_dir / (name + "-reader-check.c")
        exe = args.output_dir / (name + "-reader-check.exe")
        c_file.write_text(HARNESS.replace("/* ACTUAL_FUNCTION */", function_text(source)), encoding="utf-8")
        compiled = subprocess.run([gcc, "-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
                                   str(c_file), "-o", str(exe)], capture_output=True, text=True)
        if compiled.returncode:
            raise SystemExit(compiled.stderr)
        result = subprocess.run([str(exe)], capture_output=True, text=True)
        print(name.upper())
        print(result.stdout, end="")
        statuses[name] = result
    before = statuses["upstream"]
    after = statuses["patched"]
    if before.returncode != 1 or "SUMMARY failed=3 total=8" not in before.stdout:
        raise SystemExit("Upstream regression did not reproduce as expected.")
    if after.returncode != 0:
        raise SystemExit("Patched source check failed.")
    print("REGRESSION VERIFIED: three upstream read-error cases fixed; no physical SD was tested.")


if __name__ == "__main__":
    main()
