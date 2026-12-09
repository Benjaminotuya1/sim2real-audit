import win32com.client as win32, os, sys
p=os.path.abspath(sys.argv[1])
w=win32.Dispatch("Word.Application"); w.Visible=False
d=w.Documents.Open(p, ReadOnly=False)
out=os.path.splitext(p)[0]+".pdf"
d.ExportAsFixedFormat(out, 17)
pages=d.ComputeStatistics(2)
d.Close(False)
try: w.Quit()
except Exception: pass
print(os.path.basename(out), "pages", pages, "bytes", os.path.getsize(out))
