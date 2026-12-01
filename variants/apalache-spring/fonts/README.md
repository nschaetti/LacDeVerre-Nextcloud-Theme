# Variant fonts

Set `--ldv-font-family` in tokens.css to a system font or fallback stack.
For bundled fonts, place `variable.woff2` (weights 100–900), or `regular.woff2`
(400) and optionally `bold.woff2` (700) here. The compiler emits @font-face and
uses the bundled family ahead of the fallback stack. Include the font's
redistribution license. No font is downloaded automatically.
