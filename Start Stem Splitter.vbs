Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

folder = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = folder & "\.venv\Scripts\pythonw.exe"
app = folder & "\app.py"

If Not fso.FileExists(pythonw) Then
    MsgBox "The project Python environment was not found.", vbExclamation, "Stem Splitter"
    WScript.Quit 1
End If

shell.CurrentDirectory = folder
shell.Run """" & pythonw & """ """ & app & """", 0, False