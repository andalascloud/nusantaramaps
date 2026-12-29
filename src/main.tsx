import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Map, NavigationControl, setWorkerUrl} from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Boxes,
  Bell,
  Check,
  ChevronDown,
  Clock3,
  Copy,
  Database,
  ExternalLink,
  KeyRound,
  Layers3,
  LockKeyhole,
  MapPinned,
  Radio,
  Search,
  Server,
  ShieldCheck,
  Signal,
  Zap,
} from 'lucide-react';
import {pathForSection, sectionForPath, type DashboardSection} from './navigation';
import 'maplibre-gl/dist/maplibre-gl.css';
import './style.css';

setWorkerUrl(workerUrl);

const navigation: {section: DashboardSection; label: string; icon: React.ReactNode}[] = [
  {section: 'map', label: 'Peta', icon: <Layers3 size={19}/>},
  {section: 'services', label: 'Layanan', icon: <Server size={19}/>},
  {section: 'analytics', label: 'Analitik', icon: <Activity size={19}/>},
  {section: 'security', label: 'Keamanan', icon: <ShieldCheck size={19}/>},
];

function App() {
  const mapEl = useRef<HTMLDivElement>(null);
  const [section, setSection] = useState<DashboardSection>(() => sectionForPath(window.location.pathname));
  const [range, setRange] = useState('24 jam');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const syncLocation = () => setSection(sectionForPath(window.location.pathname));
    window.addEventListener('popstate', syncLocation);
    return () => window.removeEventListener('popstate', syncLocation);
  }, []);

  const navigate = (next: DashboardSection) => {
    const nextPath = pathForSection(next);
    if (window.location.pathname !== nextPath) window.history.pushState({section: next}, '', nextPath);
    setSection(next);
  };

  useEffect(() => {
    if (section !== 'map' || !mapEl.current) return;
    const map = new Map({
      container: mapEl.current,
      style: import.meta.env.VITE_MAP_STYLE || 'https://tiles.openfreemap.org/styles/liberty',
      center: [117.1, -2.2],
      zoom: 4.2,
      attributionControl: {compact: true},
    });
    map.addControl(new NavigationControl({visualizePitch: false}), 'top-right');
    if (import.meta.env.VITE_ENABLE_POSTGIS_TILES === 'true') {
      map.on('load', () => {
        map.addSource('osm-lines', {
          type: 'vector',
          tiles: [`${location.origin}/tiles/osm_lines/{z}/{x}/{y}`],
          minzoom: 0,
          maxzoom: 14,
        });
        map.addLayer({
          id: 'osm-lines',
          type: 'line',
          source: 'osm-lines',
          'source-layer': 'osm_lines',
          paint: {
            'line-color': '#18a999',
            'line-width': ['interpolate', ['linear'], ['zoom'], 4, 0.35, 12, 1.4],
            'line-opacity': 0.62,
          },
        });
      });
    }
    return () => map.remove();
  }, [section]);

  const copy = async () => {
    try {
      await navigator.clipboard?.writeText(`${location.origin}/api/v1/tiles`);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      setCopied(false);
    }
  };

  const pageTitle: Record<DashboardSection, string> = {
    map: 'Indonesia Operations',
    services: 'Layanan platform',
    analytics: 'Analitik API',
    security: 'Keamanan platform',
  };

  return (
    <div className="shell">
      <nav className="rail" aria-label="Navigasi utama">
        <a className="brandmark" href="/" aria-label="GeoNusantara — Peta" onClick={(event) => {
          if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          navigate('map');
        }}><MapPinned size={21}/></a>
        <div className="rail-line"/>
        {navigation.map((item) => (
          <a
            key={item.section}
            className="rail-btn"
            href={pathForSection(item.section)}
            title={item.label}
            aria-label={item.label}
            aria-current={section === item.section ? 'page' : undefined}
            onClick={(event) => {
              if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
              event.preventDefault();
              navigate(item.section);
            }}
          >
            {item.icon}
          </a>
        ))}
        <div className="rail-bottom">
          <button className="rail-btn" title="Aset" aria-label="Aset"><Boxes size={19}/></button>
          <div className="avatar" aria-label="GeoNusantara">GN</div>
        </div>
      </nav>

      <main className="main">
        <header className="topbar">
          <div>
            <div className="eyebrow">GEOSPATIAL PLATFORM <span className="dot"/> ENVIRONMENT / LOCAL DEMO</div>
            <h1>{pageTitle[section]}</h1>
          </div>
          <div className="top-actions">
            <div className="search"><Search size={15}/><span>Cari layer, tile, atau lokasi…</span><kbd>⌘ K</kbd></div>
            <button className="icon-btn" aria-label="Notifikasi"><Bell size={17}/><i/></button>
            <div className="user"><div className="avatar">GN</div><span>GeoNusantara</span><ChevronDown size={14}/></div>
          </div>
        </header>

        {section === 'map' && (
          <>
            <section className="statusbar">
              <div className="live"><span className="pulse"/> Semua sistem operasional</div>
              <span className="sep"/>
              <span><Clock3 size={14}/> Diperbarui 14 detik lalu</span>
              <span className="right-note">DATA CONTOH · Preview tidak terhubung ke PostGIS Compose</span>
            </section>
            <section className="map-layout">
              <div className="map-wrap">
                <div className="map-tools">
                  <span className="map-label"><span className="live-dot"/> PETA LIVE</span>
                  <button className="layer-btn"><Layers3 size={15}/> Layer <ChevronDown size={13}/></button>
                </div>
                <div className="map" ref={mapEl}/>
                <div className="map-attrib">© OpenStreetMap contributors · gaya peta OpenFreeMap Liberty</div>
                <div className="map-coord">117.1° BT&nbsp;&nbsp; 2.2° LS</div>
              </div>
              <aside className="side">
                <div className="side-head"><div><div className="eyebrow">SERVICE HEALTH</div><h2>Infrastruktur</h2></div><a className="ghost" href="/services" onClick={(event) => {event.preventDefault(); navigate('services')}}>Lihat status <ArrowUpRight size={13}/></a></div>
                <div className="service-list">
                  <Service icon={<Database/>} title="PostGIS" subtitle="PostgreSQL · spatial" value="99.98%"/>
                  <Service icon={<Layers3/>} title="Vector tiles" subtitle="Martin · MVT" value="42 ms"/>
                  <Service icon={<Radio/>} title="API Gateway" subtitle="FastAPI · v1" value="99.95%"/>
                  <Service icon={<Zap/>} title="Redis Cache" subtitle="MVT cache · TTL 1 jam" value="READY"/>
                </div>
                <div className="tilebox">
                  <div className="tilebox-title"><span>API ENDPOINT</span><span className="tiny-live"><i/> READY</span></div>
                  <div className="endpoint"><code>/api/v1/tiles</code><button onClick={copy} aria-label="Salin endpoint"><Copy size={14}/></button></div>
                  <div className="tilebox-foot">{copied ? 'Endpoint disalin' : 'Autentikasi menggunakan X-API-Key'}</div>
                </div>
                <div className="ingest"><div className="ingest-icon"><Zap size={16}/></div><div><b>Impor data OSM</b><p>Job manual · file PBF lokal</p></div><span className="badge">SIAP</span></div>
              </aside>
            </section>
            <section className="metrics">
              <Metric label="REQUEST API" value="2.84M" delta="↑ 12.8%" icon={<Activity/>} color="teal"/>
              <Metric label="TILE DIKIRIM" value="18.2M" delta="↑ 8.4%" icon={<Layers3/>} color="blue"/>
              <Metric label="LATENSI P95" value="86 ms" delta="↓ 14 ms" icon={<Zap/>} color="amber"/>
              <Metric label="MVT CACHE HIT" value="87.4%" delta="Data contoh · TTL 1 jam" icon={<Zap/>} color="violet"/>
            </section>
            <section className="bottom">
              <TrafficPanel range={range} onToggle={() => setRange(range === '24 jam' ? '7 hari' : '24 jam')}/>
              <div className="panel activity-panel">
                <div className="panel-head"><div><div className="eyebrow">SYSTEM EVENTS</div><h3>Aktivitas terbaru</h3></div><a className="ghost" href="/analytics" onClick={(event) => {event.preventDefault(); navigate('analytics')}}>Lihat log <ArrowUpRight size={13}/></a></div>
                <Event status="ok" time="14:32:08" title="Vector tile request normal" info="/public.osm_roads · 200 OK · 38 ms"/>
                <Event status="ok" time="14:31:52" title="Database pool stabil" info="34 koneksi aktif · 120 maksimum"/>
                <Event status="warn" time="14:28:41" title="PBF belum diimpor" info="Jalankan: docker compose --profile import run --rm osm-import"/>
              </div>
            </section>
          </>
        )}
        {section === 'services' && <ServicesPage/>}
        {section === 'analytics' && <AnalyticsPage range={range} setRange={setRange}/>}
        {section === 'security' && <SecurityPage/>}

        <footer><span>GEONUSANTARA <b>·</b> CONTROL PLANE v1.0</span><span><i className="footer-dot"/> Monitoring berjalan <b>·</b> <a href="/api/v1/openapi.json">OpenAPI</a></span></footer>
      </main>
    </div>
  );
}

function ServicesPage() {
  return (
    <div className="view-page">
      <PageIntro eyebrow="KATALOG LAYANAN" title="Layanan platform" description="Ringkasan komponen inti untuk ingest data, menyajikan tile, dan melayani aplikasi."/>
      <div className="demo-note"><Signal size={14}/> Status dan angka di halaman Preview adalah data contoh, bukan telemetri live.</div>
      <section className="service-cards">
        <ServiceCard icon={<Radio/>} title="API Gateway" subtitle="FastAPI · REST v1" value="99,95%" detail="Kontrak API, health check, metadata tile, dan proxy vector tile."/>
        <ServiceCard icon={<Database/>} title="PostGIS" subtitle="PostgreSQL · spatial" value="99,98%" detail="Penyimpanan utama data spasial hasil impor OpenStreetMap."/>
        <ServiceCard icon={<Layers3/>} title="Vector tiles" subtitle="Martin · MVT" value="42 ms" detail="Menyajikan tile vektor dari sumber PostGIS untuk peta interaktif."/>
        <ServiceCard icon={<Zap/>} title="Redis Cache" subtitle="Cache-aside · MVT + metadata" value="READY" detail="Mengurangi pengambilan berulang; API tetap berjalan saat cache gagal."/>
      </section>
      <section className="panel flow-panel">
        <div className="panel-head"><div><div className="eyebrow">ALUR DATA</div><h3>Dari dataset ke aplikasi</h3></div><span className="demo-pill">CONTOH</span></div>
        <div className="flow-steps"><span>OSM PBF</span><ArrowUpRight size={15}/><span>osm2pgsql</span><ArrowUpRight size={15}/><span>PostGIS</span><ArrowUpRight size={15}/><span>Martin + Redis</span><ArrowUpRight size={15}/><span>Tile API</span></div>
      </section>
    </div>
  );
}

function AnalyticsPage({range, setRange}: {range: string; setRange: (value: string) => void}) {
  return (
    <div className="view-page">
      <PageIntro eyebrow="OBSERVABILITY" title="Analitik API" description="Pola penggunaan, performa layanan, dan cache untuk membantu evaluasi operasional."/>
      <div className="demo-note"><Signal size={14}/> Data pada Preview bersifat ilustratif; dashboard belum tersambung ke stack Compose.</div>
      <section className="metrics analytics-metrics">
        <Metric label="REQUEST API" value="2.84M" delta="↑ 12.8% · contoh" icon={<Activity/>} color="teal"/>
        <Metric label="TILE DIKIRIM" value="18.2M" delta="↑ 8.4% · contoh" icon={<Layers3/>} color="blue"/>
        <Metric label="LATENSI P95" value="86 ms" delta="↓ 14 ms · contoh" icon={<Zap/>} color="amber"/>
        <Metric label="MVT CACHE HIT" value="87.4%" delta="Contoh · TTL 1 jam" icon={<Zap/>} color="violet"/>
      </section>
      <section className="analytics-columns">
        <TrafficPanel range={range} onToggle={() => setRange(range === '24 jam' ? '7 hari' : '24 jam')}/>
        <div className="panel">
          <div className="panel-head"><div><div className="eyebrow">CACHE MVT</div><h3>Ringkasan cache</h3></div><Zap size={16} className="muted-icon"/></div>
          <div className="analytics-row"><span>Hit</span><b>87,4%</b><span className="row-tag good">CONTOH</span></div>
          <div className="bar-track"><i style={{width: '87.4%'}}/></div>
          <div className="analytics-row"><span>Miss / fallback</span><b>12,6%</b><span className="row-tag">CONTOH</span></div>
          <p className="panel-copy">Pada deployment, evaluasi hit ratio bersama latency dan eviction Redis. Angka di sini tidak berasal dari telemetri live.</p>
        </div>
      </section>
      <section className="panel layer-panel">
        <div className="panel-head"><div><div className="eyebrow">TILE REQUESTS</div><h3>Aktivitas per sumber</h3></div><span className="demo-pill">DATA CONTOH</span></div>
        <DataRow label="osm_roads" value="8,2M" width="82%"/>
        <DataRow label="osm_places" value="5,6M" width="61%"/>
        <DataRow label="osm_water" value="4,4M" width="48%"/>
      </section>
    </div>
  );
}

function SecurityPage() {
  return (
    <div className="view-page">
      <PageIntro eyebrow="SECURITY POSTURE" title="Keamanan platform" description="Panduan status kontrol akses dan hardening sebelum layanan dipakai di produksi."/>
      <div className="demo-note warning-note"><AlertTriangle size={14}/> Ini ringkasan konfigurasi contoh, bukan hasil pemindaian keamanan live.</div>
      <section className="security-cards">
        <SecurityCard icon={<KeyRound/>} title="Kunci API" status="Perlu ditinjau" tone="warn" detail="Simpan API key di environment backend; ganti semua nilai contoh sebelum deployment."/>
        <SecurityCard icon={<LockKeyhole/>} title="Kontrol akses" status="X-API-Key" tone="good" detail="Gunakan autentikasi untuk endpoint privat. Tile MVT mengikuti kontrak akses yang dikonfigurasi."/>
        <SecurityCard icon={<ShieldCheck/>} title="Transport & header" status="Periksa deployment" tone="warn" detail="Aktifkan TLS, batasi akses jaringan, dan verifikasi reverse proxy di lingkungan produksi."/>
        <SecurityCard icon={<Activity/>} title="Audit log" status="JSON · Loki" tone="good" detail="Tinjau log API secara berkala dan pastikan kredensial maupun data sensitif tidak tercatat."/>
      </section>
      <section className="panel checklist-panel">
        <div className="panel-head"><div><div className="eyebrow">CHECKLIST PRODUKSI</div><h3>Langkah hardening</h3></div><span className="demo-pill">MANUAL</span></div>
        <CheckItem text="Ganti password database dan API key contoh."/>
        <CheckItem text="Batasi eksposur port layanan internal; pasang TLS dan firewall."/>
        <CheckItem text="Tinjau rate limit, rotasi kredensial, retensi log, dan kebijakan backup."/>
      </section>
    </div>
  );
}

function PageIntro({eyebrow, title, description}: {eyebrow: string; title: string; description: string}) {
  return <div className="view-intro"><div><div className="eyebrow">{eyebrow}</div><h2>{title}</h2><p>{description}</p></div><span className="demo-pill">PREVIEW · DEMO</span></div>;
}

function ServiceCard({icon, title, subtitle, value, detail}: {icon: React.ReactNode; title: string; subtitle: string; value: string; detail: string}) {
  return <article className="service-card"><div className="service-card-top"><div className="service-icon">{icon}</div><span className="service-card-status"><i/>{value}</span></div><div className="eyebrow">{subtitle}</div><h3>{title}</h3><p>{detail}</p></article>;
}

function SecurityCard({icon, title, status, tone, detail}: {icon: React.ReactNode; title: string; status: string; tone: 'good' | 'warn'; detail: string}) {
  return <article className="security-card"><div className="security-card-head"><span className="security-icon">{icon}</span><span className={`security-status ${tone}`}>{status}</span></div><h3>{title}</h3><p>{detail}</p></article>;
}

function CheckItem({text}: {text: string}) {
  return <div className="check-item"><span><Check size={13}/></span><p>{text}</p></div>;
}

function DataRow({label, value, width}: {label: string; value: string; width: string}) {
  return <div className="data-row"><div><span>{label}</span><b>{value}</b></div><div className="bar-track"><i style={{width}}/></div></div>;
}

function TrafficPanel({range, onToggle}: {range: string; onToggle: () => void}) {
  const xLabels = range === '24 jam' ? ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00'] : ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];
  const yLabels = range === '24 jam' ? ['80k', '60k', '40k', '20k', '0'] : ['560k', '420k', '280k', '140k', '0'];
  return (
    <div className="panel traffic-panel">
      <div className="panel-head"><div><div className="eyebrow">TRAFFIC ANALYTICS · CONTOH</div><h3>Volume permintaan</h3></div><button className="select" onClick={onToggle} aria-label="Ubah rentang analitik">{range}<ChevronDown size={14}/></button></div>
      <div className="chart">
        <div className="yaxis">{yLabels.map((label) => <span key={label}>{label}</span>)}</div>
        <div className="plot">
          <div className="gridlines"><i/><i/><i/><i/><i/></div>
          <svg viewBox="0 0 760 132" preserveAspectRatio="none" role="img" aria-label={`Grafik volume permintaan contoh untuk ${range}`}>
            <defs><linearGradient id="traffic-fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#38d6c5" stopOpacity=".24"/><stop offset="1" stopColor="#38d6c5" stopOpacity="0"/></linearGradient></defs>
            <path d="M0 99 C25 92 32 106 55 88 S88 89 105 77 132 84 151 68 178 77 198 69 225 84 247 65 275 60 292 73 321 66 338 52 364 67 386 45 411 51 434 38 460 56 481 30 510 45 531 35 553 51 580 29 607 38 629 22 651 44 674 25 698 29 719 17 741 28 760 9 L760 132 L0 132 Z" fill="url(#traffic-fill)"/>
            <path d="M0 99 C25 92 32 106 55 88 S88 89 105 77 132 84 151 68 178 77 198 69 225 84 247 65 275 60 292 73 321 66 338 52 364 67 386 45 411 51 434 38 460 56 481 30 510 45 531 35 553 51 580 29 607 38 629 22 651 44 674 25 698 29 719 17 741 28 760 9" fill="none" stroke="#38d6c5" strokeWidth="2.5" vectorEffect="non-scaling-stroke"/>
          </svg>
          <div className="xaxis">{xLabels.map((label) => <span key={label}>{label}</span>)}</div>
        </div>
      </div>
    </div>
  );
}

function Service({icon, title, subtitle, value}: {icon: React.ReactNode; title: string; subtitle: string; value: string}) {
  return <div className="service"><div className="service-icon">{icon}</div><div className="service-name"><b>{title}</b><span>{subtitle}</span></div><div className="service-status"><i/>{value}</div></div>;
}

function Metric({label, value, delta, icon, color}: {label: string; value: string; delta: string; icon: React.ReactNode; color: string}) {
  return <div className="metric"><div className="metric-top"><span>{label}</span><i className={color}>{icon}</i></div><div className="metric-value">{value}</div><div className="metric-delta">{delta}</div></div>;
}

function Event({status, time, title, info}: {status: string; time: string; title: string; info: string}) {
  return <div className="event"><span className={`event-dot ${status}`}/><time>{time}</time><div><b>{title}</b><span>{info}</span></div></div>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
