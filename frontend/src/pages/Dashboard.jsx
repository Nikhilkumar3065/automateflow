import { useEffect, useState } from "react";

import {
  Workflow,
  Activity,
  CheckCircle2,
  XCircle,
  RefreshCw,
  History,
} from "lucide-react";

import api from "../services/api";


export default function Dashboard({ auth }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [refreshCount, setRefreshCount] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    const loadDashboard = async () => {
      setLoading(true);
      setError("");

      try {
        const response = await api.get(
          "executions/dashboard/",
          {
            signal: controller.signal,
          }
        );

        if (!controller.signal.aborted) {
          setStats(response.data);
        }
      } catch {
        if (!controller.signal.aborted) {
          setError(
            "Unable to load dashboard. Please check your connection or sign in again."
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    };

    loadDashboard();

    return () => controller.abort();
  }, [refreshCount]);

  const cards = [
    {
      title: "Total Workflows",
      value: stats?.total_workflows,
      icon: Workflow,
      color: "blue",
    },
    {
      title: "Active Workflows",
      value: stats?.active_workflows,
      icon: Activity,
      color: "purple",
    },
    {
      title: "Successful Runs",
      value: stats?.successful_runs,
      icon: CheckCircle2,
      color: "green",
    },
    {
      title: "Failed Runs",
      value: stats?.failed_runs,
      icon: XCircle,
      color: "red",
    },
  ];

  return (
    <div className="dashboard">

      <div className="page-heading">

        <div>
          <h1>Dashboard</h1>

          <p>
            Welcome back, {auth.user?.username}.
            Monitor your automation workspace.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={() =>
            setRefreshCount((value) => value + 1)
          }
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>

      </div>

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      <div className="stats-grid">

        {cards.map(({ title, value, icon: Icon, color }) => (
          <div className="stat-card" key={title}>

            <div className={`stat-icon ${color}`}>
              <Icon size={25} />
            </div>

            <p>{title}</p>

            <h2>
              {loading ? "..." : error ? "—" : value ?? "—"}
            </h2>

          </div>
        ))}

      </div>

      <section className="dashboard-panel">

        <div className="panel-heading">
          <History size={21} />
          <h2>Recent Executions</h2>
        </div>

        {loading ? (
          <p className="empty-state">
            Loading execution history...
          </p>
        ) : error ? (
          <p className="empty-state">
            Execution history is currently unavailable.
          </p>
        ) : stats?.recent_runs?.length > 0 ? (

          <div className="table-container">
            <table>

              <thead>
                <tr>
                  <th>Workflow</th>
                  <th>Trigger</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>

              <tbody>

                {stats.recent_runs.map((run) => (
                  <tr key={run.id}>

                    <td>{run.workflow__name}</td>

                    <td>{run.trigger_type}</td>

                    <td>
                      <span
                        className={`run-status ${run.status}`}
                      >
                        {run.status}
                      </span>
                    </td>

                    <td>
                      {new Date(
                        run.created_at
                      ).toLocaleString()}
                    </td>

                  </tr>
                ))}

              </tbody>

            </table>
          </div>

        ) : (

          <div className="empty-state">

            <Workflow size={42} />

            <h3>No workflow executions yet</h3>

            <p>
              Workflow activity will appear here
              when your automations begin running.
            </p>

          </div>

        )}

      </section>

    </div>
  );
}
