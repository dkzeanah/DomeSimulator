; Private host for the MacroAutomate functions appended by fan.py.
#Requires AutoHotkey v2.0
#SingleInstance Off
#Warn All, Off

global g_Settings := Map("ActionDelay", 0), g_IsPaused := false, g_AbortSequence := false
global g_WorkflowRunning := false, g_WorkflowExecutionOptions := 0, g_ActiveLoopDepth := 0
global g_SkipNextAction := false, g_LoopBreakRequested := false, g_SpoolVariables := Map()
global g_DebugMode := false, g_StepThroughMode := false

try {
    if !ReadMawWorkflowFile(A_Args[1], &name, &seq, &message)
        throw Error(message)
    result := ExecuteSequenceVerified(seq["steps"], seq["speed"], Map("interactive", false, "sequenceName", name))
    if !result["ok"] || result["completed"] != seq["steps"].Length
        throw Error(result["error"])
    ExitApp(0)
} catch as err {
    FileAppend("ERROR " . err.Message . "`n", "*", "UTF-8-RAW")
    ExitApp(1)
}

; The only supported action is a notification rendered by the tour window.
; Never execute programs, click, type or hook the user's desktop.
ExecuteActionVerified(action, target, param, *) {
    if action != "Show Notification" || target != "" || !RegExMatch(param, "^DomeSim,([A-Za-z0-9_-]+),0$", &cue)
        throw Error("Unsupported showcase action")
    FileAppend("CUE " . cue[1] . "`n", "*", "UTF-8-RAW")
    static input := FileOpen("*", "r", "UTF-8-RAW")
    if Trim(input.ReadLine(), "`r`n") != "OK" {
        AbortSequenceHandler()
        return false
    }
    return true
}

; Disable the desktop shell, hotkeys, activity ledger and target-learning hooks.
FanFileRead(path, encoding) => FileRead(path, encoding)
DeserializeFailsafe(*) => Map()
SkipHotkey(*) => 0
ShowStatus(*) => 0
ShowNotificationBasic(*) => 0
TrackToolTip(*) => 0
LogErrorToFile(*) => 0
MsgBoxTop(*) => "No"
Autopilot_RunBegin(*) => 0
Autopilot_RunEnd(*) => 0
Autopilot_StepBegin(*) => 0
Autopilot_StepEnd(*) => 0
Crystal_RecordExecution(*) => 0
SelfHeal_Before(*) => ""
SelfHeal_Recover(*) => false
SelfHeal_Learn(*) => 0
