<p align="center">
  <img src="../docs/wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="420"/>
</p>

# Second Opinion for VS Code

VS Code companion extension for Second Opinion: A read-only trust layer and deploy gate for Flagsmith experimentation.

## Features

- **Status Bar Integration**: Instantly displays experiment verdict (`SHIP`, `HOLD`, or `DON'T SHIP`).
- **Interactive HTML Webview**: Renders full experiment report with inline SVG forest plots directly inside VS Code.
- **Branch A/B Testing**: Execute `Second Opinion: Run Local Branch A/B Test` to test features locally against main branch builds.

## Commands

- `Second Opinion: Analyze Experiment` (`secondOpinion.analyze`): Analyzes current experiment configuration.
- `Second Opinion: Open Interactive Report` (`secondOpinion.openReport`): Opens interactive HTML report in editor pane.
- `Second Opinion: Run Local Branch A/B Test` (`secondOpinion.branchRun`): Tests branch traffic routing.
