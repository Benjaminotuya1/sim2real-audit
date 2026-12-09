"""Export the Paper 2 manuscript to PDF with a fresh Word instance."""

import os
import sys

import win32com.client as win32

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.join(HERE, "manuscript")
name = sys.argv[1] if len(sys.argv) > 1 else "Paper2_Manuscript"
src = os.path.join(MS, name + ".docx")
dst = os.path.join(MS, name + ".pdf")

word = win32.Dispatch("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
d = word.Documents.Open(src, ReadOnly=False)
d.SaveAs(dst, 17)
print(name, "pages", int(d.ComputeStatistics(2)), "pdf", os.path.getsize(dst))
d.Close(False)
try:
    word.Quit()
except Exception as e:
    print("quit warn", e)
