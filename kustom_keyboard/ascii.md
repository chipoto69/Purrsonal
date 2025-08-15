# PRD — ASCII Keyboard (iOS + macOS Companion)

## Problem
Typing rich ASCII/box-drawing symbols and custom snippets on iOS/macOS is slow and fragmented. Need a **fast, personal, privacy-first keyboard** with desktop-driven presets and agent-friendly hooks.

---

## Goals
- **Immediate**: Deploy a usable ASCII/symbols/heavy layer keyboard with minimal dev overhead.
- **Configurable**: Presets stored in JSON, editable on desktop, imported/exported on device.
- **Private**: No typed content leaves device; only telemetry counts (optional).
- **Agent-Friendly**: Easy for BasementAGI agents to update presets or pull stats.

---

## Non-Goals
- No predictive text or cloud accounts.
- No remote sync without explicit user action.
- No commercial distribution at this stage.

---

## Users
- Primary: Human operator (you).
- Secondary: Multi-agent teams (BasementAGI orchestration) using snippets or injecting preset updates.

---

## Functional Requirements

### Layers
```json
{
  "layers": {
    "ascii": ["a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y","z"," ",".","/","-","_"],
    "symbols": ["@","#","$","%","&","*","(",")","+","=","{","}","[","]","<",">","|","~","^","`",";",":","?","!"],
    "heavy": ["█","▓","▒","░","─","│","┌","┐","└","┘","┼","├","┤","┬","┴","╭","╮","╰","╯","●","○","■","□"]
  },
  "snippets": ["[[. ]]", "—", "→", "←", "∴", "∵", "≡", "≈", "λ"]
}
