import {
  createBrowserRouter, RouterProvider,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import Workflows from "./pages/Workflows";
import WorkflowDetails from "./pages/WorkflowDetails";
import RunHistory from "./pages/RunHistory";
import RunDetails from "./pages/RunDetails";
import Credentials from "./pages/Credentials";
import Records from "./pages/Records";

import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";

import useAuth from "./hooks/useAuth";

import "./App.css";


function AppRoutes() {
  const auth = useAuth();

  if (auth.loading) {
    return (
      <div className="page-loader">
        Loading AutomateFlow...
      </div>
    );
  }

  return (
    <Routes>

      <Route
        path="/"
        element={
          <Navigate
            to={
              auth.isAuthenticated
                ? "/dashboard"
                : "/login"
            }
            replace
          />
        }
      />

      <Route
        path="/login"
        element={
          auth.isAuthenticated
            ? <Navigate to="/dashboard" replace />
            : <Login auth={auth} />
        }
      />

      <Route
        path="/register"
        element={
          auth.isAuthenticated
            ? <Navigate to="/dashboard" replace />
            : <Register auth={auth} />
        }
      />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute auth={auth}>

            <Layout auth={auth}>
              <Dashboard auth={auth} />
            </Layout>

          </ProtectedRoute>
        }
      />

      <Route path="/credentials" element={
        <ProtectedRoute auth={auth}><Layout auth={auth}><Credentials /></Layout></ProtectedRoute>
      } />
      <Route path="/records" element={
        <ProtectedRoute auth={auth}><Layout auth={auth}><Records /></Layout></ProtectedRoute>
      } />
      <Route path="/runs" element={
        <ProtectedRoute auth={auth}><Layout auth={auth}><RunHistory /></Layout></ProtectedRoute>
      } />
      <Route path="/runs/:id" element={
        <ProtectedRoute auth={auth}><Layout auth={auth}><RunDetails /></Layout></ProtectedRoute>
      } />
      <Route path="/workflows" element={
        <ProtectedRoute auth={auth}>
          <Layout auth={auth}><Workflows /></Layout>
        </ProtectedRoute>
      } />
      <Route path="/workflows/:id" element={
        <ProtectedRoute auth={auth}>
          <Layout auth={auth}><WorkflowDetails /></Layout>
        </ProtectedRoute>
      } />

      <Route
        path="*"
        element={<Navigate to="/" replace />}
      />

    </Routes>
  );
}


const router = createBrowserRouter([{ path: "*", element: <AppRoutes /> }]);

export default function App() {
  return <RouterProvider router={router} />;
}
