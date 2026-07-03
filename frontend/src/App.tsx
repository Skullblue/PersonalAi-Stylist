import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";
import Login from "./pages/auth/Login";
import Signup from "./pages/auth/Signup";
import ForgotPassword from "./pages/auth/ForgotPassword";
import ResetPassword from "./pages/auth/ResetPassword";
import Dashboard from "./pages/Dashboard";
import WardrobeList from "./pages/wardrobe/WardrobeList";
import WardrobeCreate from "./pages/wardrobe/WardrobeCreate";
import WardrobeDetail from "./pages/wardrobe/WardrobeDetail";
import OutfitsPage from "./pages/outfits/OutfitsPage";
import OutfitDetail from "./pages/outfits/OutfitDetail";
import Chat from "./pages/Chat";
import Profile from "./pages/Profile";
import Settings from "./pages/Settings";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route path="/" element={<Dashboard />} />
            <Route path="/wardrobe" element={<WardrobeList />} />
            <Route path="/wardrobe/new" element={<WardrobeCreate />} />
            <Route path="/wardrobe/:id" element={<WardrobeDetail />} />
            <Route path="/outfits" element={<OutfitsPage />} />
            <Route path="/outfits/:id" element={<OutfitDetail />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
