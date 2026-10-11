// KWin script: activate the first Konsole window. Wayland lets only KWin raise another app's window.
for (const w of workspace.windowList()) {
    if (w.resourceClass == "org.kde.konsole") {
        if (w.minimized)
            w.minimized = false;
        workspace.activeWindow = w;
        break;
    }
}
