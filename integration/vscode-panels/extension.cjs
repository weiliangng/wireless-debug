const vscode = require('vscode');
const path = require('path');

exports.activate = context => {
    let running;
    const run = () => {
        if (!running) {
            // Reload only this helper's own operation module, never VS Code or
            // its GDB extension host. Keep the user's current session intact.
            const modulePath = path.join(context.extensionPath, 'panelSetup.cjs');
            delete require.cache[require.resolve(modulePath)];
            running = Promise.resolve(require(modulePath)(context)).catch(error => {
                vscode.window.showErrorMessage(String(error));
            }).finally(() => { running = undefined; });
        }
        return running;
    };
    context.subscriptions.push(vscode.commands.registerCommand('wirelessDebug.configureWorkbench', run));
    context.subscriptions.push(vscode.window.registerUriHandler({handleUri(uri) {
        if (uri.path === '/setup') return run();
    }}));
    const initial = () => {
        if (!context.workspaceState.get('initialSetupComplete', false)
            && vscode.workspace.workspaceFolders?.some(f => f.name === 'robot_firmware')
            && vscode.debug.activeDebugSession?.type === 'cortex-debug') return run();
    };
    context.subscriptions.push(vscode.debug.onDidStartDebugSession(initial));
    initial();
};
