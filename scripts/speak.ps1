$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  $voice.SelectVoice('Microsoft Zira Desktop')
  $voice.Rate = 0
  $lines = Get-Content -LiteralPath (Join-Path $PWD 'lines.json') -Raw -Encoding UTF8 | ConvertFrom-Json
  $i=0
  foreach ($line in $lines) {
    $voice.SetOutputToWaveFile((Join-Path $PWD "$i.wav"))
    $voice.Speak([string]$line)
    $voice.SetOutputToNull()
    $i++
  }
} finally { $voice.Dispose() }
