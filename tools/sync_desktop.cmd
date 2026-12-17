@echo off
rem Desktop copy of this project (Kyle, 2026-12-16: "build a desktop copy of our repo that keeps copying/updating
rem (simon-billinge)"; "i want to be able to click a .html to open the webpage").
rem
rem   Desktop\simon-billinge\
rem     1 Start here - before and after.pdf      (when review\ has one)
rem     2 New website\                           Open the new website.html + the site   (when site\ exists)
rem     3 Research\                              dossier, exemplar survey, design brief
rem     4 Archive - first rebuild (Dec 16)\      the phase 1-2 rebuild Kyle set aside, both sites + its PDF
rem     5 Project files (repo copy)\             everything, minus .git
rem
rem The master is Documents\2Projects\billinge-websites. Every run OVERWRITES the Desktop copy to match (robocopy /MIR),
rem so edits made on the Desktop are lost. Run every 10 minutes by the scheduled task "simon-billinge desktop sync"
rem (action: conhost.exe --headless cmd /c this file; allowed on battery), and by hand any time.
setlocal
set "SRC=%USERPROFILE%\Documents\2Projects\billinge-websites"
set "DST=%USERPROFILE%\Desktop\simon-billinge"
set "LOG=%USERPROFILE%\Documents\2Projects\billinge-websites-desktop-sync.log"
set "OLD=%SRC%\archive\2026-12-16_first-rebuild"
set "RC=/R:1 /W:1 /NFL /NDL /NJH /NJS /NP"
if not exist "%DST%" mkdir "%DST%"
echo sync %DATE% %TIME% > "%LOG%"
rem A build deletes and rewrites site\ ; mirroring then would put a half-built site on the Desktop. The builder holds
rem site\.building while it runs, so skip this run and catch up at the next one.
if exist "%SRC%\site\.building" (echo skipped: build in progress >> "%LOG%" & exit /b 0)

if exist "%SRC%\site\index.html" (
  robocopy "%SRC%\site" "%DST%\2 New website" /MIR /XF "Open the new website.html" .building %RC% >> "%LOG%"
  copy /Y "%SRC%\tools\launcher.html" "%DST%\2 New website\Open the new website.html" >nul
)
if exist "%SRC%\review\before-and-after.pdf" copy /Y "%SRC%\review\before-and-after.pdf" "%DST%\1 Start here - before and after.pdf" >nul
robocopy "%SRC%\research" "%DST%\3 Research" /MIR %RC% >> "%LOG%"

set "AR=%DST%\4 Archive - first rebuild (Dec 16)"
robocopy "%OLD%\sites\thebillingegroup.com" "%AR%\thebillingegroup.com" /MIR /XF "Open the old rebuild.html" %RC% >> "%LOG%"
robocopy "%OLD%\sites\billingegroup.github.io" "%AR%\billingegroup.github.io" /MIR /XF "Open the old rebuild.html" %RC% >> "%LOG%"
copy /Y "%SRC%\tools\launcher.html" "%AR%\thebillingegroup.com\Open the old rebuild.html" >nul
copy /Y "%SRC%\tools\launcher.html" "%AR%\billingegroup.github.io\Open the old rebuild.html" >nul
copy /Y "%OLD%\review\Billinge websites - before and after.pdf" "%AR%\before and after (first rebuild).pdf" >nul

robocopy "%SRC%" "%DST%\5 Project files (repo copy)" /MIR /XD .git __pycache__ "%SRC%\sources\archive" /XF .building *.part %RC% >> "%LOG%"

rem remove anything at the top level that is not one of the items above (older layouts)
for /d %%D in ("%DST%\*") do (
  if /I not "%%~nxD"=="2 New website" if /I not "%%~nxD"=="3 Research" if /I not "%%~nxD"=="4 Archive - first rebuild (Dec 16)" if /I not "%%~nxD"=="5 Project files (repo copy)" rd /s /q "%%D"
)
if not exist "%SRC%\review\before-and-after.pdf" if exist "%DST%\1 Start here - before and after.pdf" del /q "%DST%\1 Start here - before and after.pdf"
if exist "%DST%\READ ME.txt" del /q "%DST%\READ ME.txt"
echo done %TIME% >> "%LOG%"
exit /b 0
