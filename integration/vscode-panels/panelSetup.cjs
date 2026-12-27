const vscode = require('vscode');

const WATCHES = [
    'SystemCoreClock',
    'xTickCount',
    'uxCurrentNumberOfTasks',
    'xFreeBytesRemaining',
    '((TCB_t *)pxCurrentTCB)->pcTaskName',
    'ref_robot_data',
    'ref_power_data',
    'ref_game_state',
    'ref_robot_data_txno',
    'ref_power_data_txno',
    '$pc',
    '$sp'
];
const VIEWS = [
    'workbench.debug.action.focusVariablesView',
    'workbench.debug.action.focusCallStackView',
    'workbench.debug.action.focusBreakpointsView',
    'workbench.debug.action.focusWatchView'
];
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

module.exports = context => {
    const output = vscode.window.createOutputChannel('Wireless Debug Setup');
    context.subscriptions.push(output);
    async function setup() {
        const folder = vscode.workspace.workspaceFolders?.find(f => f.name === 'robot_firmware');
        if (!folder) throw new Error('Open the robot_firmware folder before setting up its debugger panels.');
        const reportUri = vscode.Uri.joinPath(folder.uri, '.vscode', 'wireless-debug-panels-status.json');
        const report = {started: new Date().toISOString(), watches: [], views: [], errors: []};
        const save = () => vscode.workspace.fs.writeFile(reportUri, Buffer.from(JSON.stringify(report, null, 2) + '\n'));
        try {
            const session = vscode.debug.activeDebugSession;
            if (!session || session.type !== 'cortex-debug' || session.configuration.gdbTarget !== '192.168.4.1:2345') {
                throw new Error('Start the Wireless Cortex-Debug configuration first; no session was restarted or flashed.');
            }
            report.session = session.name;
            const commands = new Set(await vscode.commands.getCommands(true));
            await vscode.commands.executeCommand('workbench.view.debug');
            // These views belong to other probe backends, or need an SVD/live
            // watch configuration. Leaving empty providers visible obscures
            // the standard Variables/Watch/Call Stack views on this setup.
            report.hiddenEmptyViews = [];
            for (const view of [
                'platformio-debug.peripherals', 'platformio-debug.registers',
                'platformio-debug.memory', 'platformio-debug.disassembly',
                'st-cube-debug-core.device-view', 'st-cube-debug-core.live-watch',
                'st-cube-fault-detector.faultStatusRegisters',
                'stm32cube-ide-registers.peripheral-treetable',
                'cortex-debug.liveWatch', 'mcu-debug.peripheral-viewer.svd'
            ]) {
                const command = view + '.removeView';
                if (commands.has(command)) {
                    await vscode.commands.executeCommand(command);
                    report.hiddenEmptyViews.push(view);
                }
            }
            for (const view of VIEWS) {
                const command = view;
                if (!commands.has(command)) throw new Error('Missing built-in view command: ' + command);
                await vscode.commands.executeCommand(command);
                report.views.push(view);
            }
            let alreadyStopped = false;
            try {
                const before = await session.customRequest('stackTrace', {threadId: 1, startFrame: 0, levels: 1});
                report.before = before;
                alreadyStopped = before.stackFrames?.length > 0 && before.stackFrames[0].name !== 'cortex-debug-dummy';
            } catch (_) { /* A running target may reject stack queries. */ }
            report.previouslyPaused = alreadyStopped;
            if (!alreadyStopped) report.pauseReply = await session.customRequest('pause', {threadId: 1});
            let frames = [];
            for (let i = 0; i < 50; ++i) {
                try {
                    frames = (await session.customRequest('stackTrace', {threadId: 1, startFrame: 0, levels: 8})).stackFrames || [];
                    if (frames.length && frames[0].name !== 'cortex-debug-dummy') break;
                } catch (_) { /* The stop notification may still be in transit. */ }
                await delay(100);
            }
            report.lastFrames = frames;
            if (!frames.length || frames[0].name === 'cortex-debug-dummy') throw new Error('No stopped stack frame received.');
            report.paused = true;
            report.frame = frames[0];
            await vscode.commands.executeCommand('workbench.action.debug.callStackTop');
            const seeded = new Set(context.workspaceState.get('seededWatches', []));
            for (const expression of WATCHES) {
                try {
                    const value = await session.customRequest('evaluate', {expression, context: 'watch', frameId: frames[0].id});
                    if (!seeded.has(expression)) {
                        await vscode.commands.executeCommand('debug.addToWatchExpressions', {variable: {evaluateName: expression}});
                        seeded.add(expression);
                    }
                    report.watches.push({expression, value: value.result, type: value.type, expandable: value.variablesReference > 0});
                    output.appendLine(`${expression}: ${value.result}`);
                } catch (error) {
                    report.errors.push({expression, message: String(error)});
                }
            }
            await context.workspaceState.update('seededWatches', [...seeded]);
            const config = vscode.workspace.getConfiguration('debug', folder.uri);
            await config.update('openDebug', 'openOnDebugBreak', vscode.ConfigurationTarget.Workspace);
            await config.update('inlineValues', 'on', vscode.ConfigurationTarget.Workspace);
            await config.update('toolBarLocation', 'floating', vscode.ConfigurationTarget.Workspace);
            if (commands.has('workbench.debug.action.focusRepl')) await vscode.commands.executeCommand('workbench.debug.action.focusRepl');
            await vscode.commands.executeCommand('workbench.debug.action.focusWatchView');
            if (!context.workspaceState.get('sizedBasicPanels', false)) {
                await vscode.commands.executeCommand('workbench.action.increaseViewSize');
                await vscode.commands.executeCommand('workbench.action.increaseViewSize');
                await context.workspaceState.update('sizedBasicPanels', true);
            }
            report.ok = report.watches.length === WATCHES.length && report.errors.length === 0;
            report.finished = new Date().toISOString();
            await save();
            await context.workspaceState.update('initialSetupComplete', true);
            vscode.window.showInformationMessage(`Wireless Debug: paused, restored basic views and saved ${report.watches.length} watches. F5 resumes.`);
        } catch (error) {
            report.errors.push({message: String(error)});
            report.ok = false;
            await save();
            throw error;
        }
    }
    return setup();
};
