import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Home from './pages/Home'
import GoldenTest from './pages/GoldenTest'
import LiveCamera from './pages/LiveCamera'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Home />} />
          <Route path="/live-camera" element={<LiveCamera />} />
          <Route path="/golden-test" element={<GoldenTest />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
