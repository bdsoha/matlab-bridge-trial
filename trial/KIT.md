# Offline test kit

This kit runs a set of tests in MATLAB and writes what it finds to one text file. It needs no internet. Python is used if there is one, and the kit also runs without it.

## How to run it

1. Unpack the zip.
2. Start MATLAB and `cd` to the unpacked `kit` folder.
3. Type:

       addpath(fullfile(pwd,'tests','matlab')); kit

To name the Python to use:

    kit('C:\path\to\python.exe')

To run without Python:

    kit('none')

The Python needs to be version 3.10 or newer, with numpy and scipy. Without that, the kit writes why and runs without Python.

The tests can take several minutes. With Python, the large data tests use several GB of memory, and fail on a machine that has less. A failed test does not stop the kit.

## What comes out

- `out/kit_result.txt`: the result. Read it line by line before you hand it on.
- `out/kit_names_found.txt`: a list of function names. It is a separate file because it lists what the installed toolbox folders hold.

Neither file holds source code or data, only made-up test values. In the result file, the kit's folder is written as `<kit>` and the temporary folder as `<tmp>`. The home folder and the folders of Python and MATLAB are written as `<home>`, `<python>` and `<matlab>`. Error messages come from MATLAB and Python as they are, so check them before you hand the file on.
