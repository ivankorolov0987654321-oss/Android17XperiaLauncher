#!/usr/bin/env python3
"""Apply small compatibility and home-screen gesture fixes before building."""

from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: patch_launcher.py PATH_TO_MainActivity.kt")

source = Path(sys.argv[1])
if not source.is_file():
    raise SystemExit(f"Launcher source not found: {source}")

code = source.read_text(encoding="utf-8")

# Keep the project compatible with the Compose version pinned in this starter.
code = code.replace("            contentWindowInsets = WindowInsets.safeDrawing\n", "", 1)
code = code.replace(
    ".combinedClickable(onClick = { drawerOpen = true }, onLongClick = { settingsOpen = true })",
    ".clickable(onClick = { drawerOpen = true })",
    1,
)

# Imports used by the home-screen swipe detector.
anchor = "import androidx.compose.foundation.background\n"
if anchor not in code:
    raise SystemExit("Could not locate the Compose foundation import section.")

imports = [
    "import androidx.compose.foundation.clickable\n",
    "import androidx.compose.foundation.gestures.awaitEachGesture\n",
    "import androidx.compose.foundation.gestures.awaitFirstDown\n",
    "import androidx.compose.ui.input.pointer.PointerEventPass\n",
    "import androidx.compose.ui.input.pointer.pointerInput\n",
    "import kotlin.math.abs\n",
]
for item in imports:
    if item not in code:
        code = code.replace(anchor, anchor + item, 1)
        anchor += item

# Detect an upward swipe on the home-screen container. The Initial pointer pass
# lets the launcher open the app drawer before the grid begins scrolling.
old_modifier = """                    .padding(horizontal = 18.dp, vertical = 10.dp),
                horizontalAlignment = Alignment.CenterHorizontally
"""
new_modifier = """                    .padding(horizontal = 18.dp, vertical = 10.dp)
                    .pointerInput(drawerOpen) {
                        awaitEachGesture {
                            val down = awaitFirstDown(
                                requireUnconsumed = false,
                                pass = PointerEventPass.Initial
                            )
                            var opened = false
                            do {
                                val event = awaitPointerEvent(PointerEventPass.Initial)
                                val change = event.changes.firstOrNull { it.id == down.id } ?: break
                                val deltaY = change.position.y - down.position.y
                                val deltaX = abs(change.position.x - down.position.x)
                                if (!opened && deltaY < -72.dp.toPx() && abs(deltaY) > deltaX * 1.25f) {
                                    opened = true
                                    drawerOpen = true
                                    change.consume()
                                }
                            } while (event.changes.any { it.pressed })
                        }
                    },
                horizontalAlignment = Alignment.CenterHorizontally
"""
if ".pointerInput(drawerOpen)" not in code:
    if old_modifier not in code:
        raise SystemExit("Could not locate the home-screen Column modifier.")
    code = code.replace(old_modifier, new_modifier, 1)

source.write_text(code, encoding="utf-8")
print("Launcher compatibility and swipe-up app drawer gesture patched.")
