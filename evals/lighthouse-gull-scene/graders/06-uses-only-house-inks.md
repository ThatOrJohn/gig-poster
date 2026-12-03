---
type: regex
pattern: '(?:#|0x)(?!(?:f5e8c8|f2b33d|e9624c|2c6b66|172840)\b)[0-9a-f]{6}\b'
flags: i
match: not_contains
target: { source: file, path: index.html }
---
