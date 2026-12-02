import { Route, Routes } from "react-router-dom";
import MainLayout from "./layouts/MainLayout";
import { ProtectedRoute, PublicOnlyRoute } from "./components/auth/RouteGuards";
import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";
import NuevaEvaluacion from "./pages/NuevaEvaluacion";
import DocumentoDetalle from "./pages/DocumentoDetalle";
import Rubricas from "./pages/Rubricas";
import Resultados from "./pages/Resultados";
import Asesoria from "./pages/Asesoria";
import Historial from "./pages/Historial";
import Configuracion from "./pages/Configuracion";

export default function App() {
  return (
    <Routes>
      <Route element={<PublicOnlyRoute />}>
        <Route path="login" element={<AuthPage modo="login" />} />
        <Route path="registro" element={<AuthPage modo="registro" />} />
      </Route>
      <Route element={<ProtectedRoute />}>
        <Route element={<MainLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="nueva-evaluacion" element={<NuevaEvaluacion />} />
          <Route path="documentos/:id" element={<DocumentoDetalle />} />
          <Route path="rubricas" element={<Rubricas />} />
          <Route path="evaluaciones/:id" element={<Resultados />} />
          <Route path="asesoria" element={<Asesoria />} />
          <Route path="asesoria/:id" element={<Asesoria />} />
          <Route path="historial" element={<Historial />} />
          <Route path="configuracion" element={<Configuracion />} />
        </Route>
      </Route>
    </Routes>
  );
}
