import Sidebar from "./Sidebar";
import Navbar from "./Navbar";

export default function Layout({ auth, children }) {
  return (
    <div className="app-layout">

      <Sidebar />

      <div className="main-layout">

        <Navbar auth={auth} />

        <main className="main-content">
          {children}
        </main>

      </div>

    </div>
  );
}