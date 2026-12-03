---
type: regex
pattern: '(?:fill|stroke|stop-color|color)\s*[=:]\s*[\"'']?\s*(?:#(?!(?:f5e8c8|f2b33d|e9624c|2c6b66|172840)\b)(?:[0-9a-f]{6}|[0-9a-f]{3})\b|(?!#|none|url|var|currentcolor|transparent|inherit)[a-z]{3,}\b)'
flags: i
match: not_contains
target: { source: file, path: ramen-machine-paid.svg }
---
