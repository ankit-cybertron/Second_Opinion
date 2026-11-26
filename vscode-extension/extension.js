const vscode = require('vscode');
const { exec } = require('child_process');
const path = require('path');
const fs = require('fs');

let statusBarItem;

function activate(context) {
    // Status Bar Item
    statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    statusBarItem.command = 'secondOpinion.openReport';
    statusBarItem.text = '$(shield) Second Opinion';
    statusBarItem.tooltip = 'Click to view Second Opinion experiment report';
    statusBarItem.show();
    context.subscriptions.push(statusBarItem);

    // Command: Analyze
    const analyzeCmd = vscode.commands.registerCommand('secondOpinion.analyze', async () => {
        const config = vscode.workspace.getConfiguration('secondOpinion');
        const cliPath = config.get('cliPath', 'so');
        const configFile = config.get('configFile', 'second-opinion.yml');

        vscode.window.showInformationMessage('Second Opinion: Analyzing experiment...');
        statusBarItem.text = '$(sync~spin) Second Opinion: Analyzing...';

        exec(`${cliPath} analyze --all --config ${configFile} --format json`, (error, stdout, stderr) => {
            try {
                const data = JSON.parse(stdout);
                updateStatusBar(data.verdict, data.exit_code);

                if (data.verdict === 'SHIP') {
                    vscode.window.showInformationMessage(`Second Opinion: SHIP (Exit 0) - All checks passed.`);
                } else if (data.verdict === 'HOLD') {
                    vscode.window.showWarningMessage(`Second Opinion: HOLD (Exit 10) - Sequential stopping holding rollout.`);
                } else {
                    vscode.window.showErrorMessage(`Second Opinion: DON'T SHIP (Exit ${data.exit_code}) - Veto triggered!`);
                }
            } catch (e) {
                statusBarItem.text = '$(shield) Second Opinion';
                vscode.window.showErrorMessage(`Second Opinion execution failed: ${stderr || e.message}`);
            }
        });
    });

    // Command: Open Report in Webview
    const openReportCmd = vscode.commands.registerCommand('secondOpinion.openReport', async () => {
        const panel = vscode.window.createWebviewPanel(
            'secondOpinionReport',
            'Second Opinion Report',
            vscode.ViewColumn.One,
            { enableScripts: true }
        );

        const config = vscode.workspace.getConfiguration('secondOpinion');
        const cliPath = config.get('cliPath', 'so');
        const configFile = config.get('configFile', 'second-opinion.yml');

        exec(`${cliPath} analyze --all --config ${configFile} --format html`, (error, stdout, stderr) => {
            if (stdout && stdout.includes('<!DOCTYPE html>')) {
                panel.webview.html = stdout;
            } else {
                panel.webview.html = `<html><body style="font-family:sans-serif;padding:20px;background:#0b0f19;color:#fff;">
                    <h2>Second Opinion Report</h2>
                    <p>Run <code>so analyze</code> or select a demo fixture to generate report data.</p>
                </body></html>`;
            }
        });
    });

    // Command: Branch Run A/B Test (WP15)
    const branchRunCmd = vscode.commands.registerCommand('secondOpinion.branchRun', async () => {
        const terminal = vscode.window.createTerminal('Second Opinion: Branch Run');
        terminal.show();
        terminal.sendText('so branch-run --simulate --requests 500');
    });

    context.subscriptions.push(analyzeCmd, openReportCmd, branchRunCmd);
}

function updateStatusBar(verdict, exitCode) {
    if (verdict === 'SHIP') {
        statusBarItem.text = '$(pass-filled) Second Opinion: SHIP';
        statusBarItem.color = '#22c55e';
    } else if (verdict === 'HOLD') {
        statusBarItem.text = '$(clock) Second Opinion: HOLD';
        statusBarItem.color = '#eab308';
    } else {
        statusBarItem.text = '$(error) Second Opinion: DON\'T SHIP';
        statusBarItem.color = '#ef4444';
    }
}

function deactivate() {}

module.exports = {
    activate,
    deactivate
};
