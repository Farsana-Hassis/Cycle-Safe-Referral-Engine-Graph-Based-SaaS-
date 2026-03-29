# Frontend Layout Rules

## General Constraints
- **Framework**: Developed strictly via React 18 & Vite CLI.
- **API Communication**: Employs an `Axios` instance (located in `src/api/client.js`) referencing `VITE_API_URL` environment flag.

## Key Component Pages

### `Dashboard.jsx` 
- Serves as the index entry displaying analytical metrics aggregated via `GET /dashboard/metrics`.
- Will poll the metric route to maintain consistent UI updates every 5 seconds.
- Distributes metrics via generic `MetricCard.jsx` wrappers.

### `GraphView.jsx`
- Displays graph interactions implementing `react-flow` tree capabilities. 
- Performs tree querying via `GET /user/{uuid}/graph`.
- Converts hierarchical HTTP responses into Node + Edge data interfaces for the visualization layer.

### `FraudMonitor.jsx`
- Iterates and parses over fraud event flags via `GET /fraud/flags`. 
- Categorizes visually via specific rules targeting the table layouts (color-coded red: cycle, amber: velocity).

### `ActivityFeed.jsx`
- Simple scrolling pane parsing recent events retrieved from the `activity_log`. 
- Refreshes matching the 5s interval clock.
