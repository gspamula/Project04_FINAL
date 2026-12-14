#!/bin/zsh
# Reopens the deck in PowerPoint and makes it sized to the laptop screen (user presses Ctrl+Cmd+F for full screen).
P="${0:A:h}/Project04_Reading_Bonji.pptx"
osascript <<OSA
tell application "Microsoft PowerPoint"
  activate
  try
    close presentation "Project04_Reading_Bonji.pptx" saving no
  end try
  delay 1
  open POSIX file "$P"
  delay 3
  set bounds of document window 1 to {0, 25, 1280, 800}
  delay 0.5
end tell
OSA
