// KWin script: activate the Konsole window that hosts the Session, else the first Konsole window.
// Wayland lets only KWin raise another app's window. jump.py fills in HOST_PIDS.
// Under zellij the Session's process descends from the zellij server, not Konsole, so the fallback is used.
const HOST_PIDS = [];
let target = null;
for (const w of workspace.windowList()) {
    if (w.resourceClass != "org.kde.konsole")
        continue;
    if (HOST_PIDS.includes(w.pid)) {
        target = w;
        break;
    }
    target = target || w;
}
if (target) {
    if (target.minimized)
        target.minimized = false;
    workspace.activeWindow = target;
}
