tell application "System Events" to tell process "ChatGPT"
set out to (name of front window) & linefeed
set els to entire contents of front window
repeat with e in els
try
if role of e is "AXStaticText" then set out to out & (value of e) & linefeed
end try
end repeat
return out
end tell
