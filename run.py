import sys
import traceback
import runpy

FOLDER = "/storage/emulated/0"
sys.path.insert(0, FOLDER)

try:
    runpy.run_path(FOLDER + "/main.py", run_name="__main__")
except BaseException:
    err = traceback.format_exc()
    print(err)
    try:
        with open(FOLDER + "/kisan_error.txt", "w") as f:
            f.write(err)
    except Exception:
        pass