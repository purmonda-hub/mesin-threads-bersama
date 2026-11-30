// Reels goresanlily: gambar diam (vektor datar) yang digerakkan pelan, tempelan (judul, chip, chat, lencana) yang muncul tepat
// di kata VO, dan teks karaoke di kartu kertas bersolatip. Masukan render/timeline.json episode (ditulis persona/lily/ig/alat/
// susun_lily.py) lewat --props; aset lewat --public-dir (folder episode).
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Nunito';

const {fontFamily} = loadFont('normal', {weights: ['700', '800', '900']});

export type Tempel =
  | {jenis: 'judul'; teks: string; sub?: string; mulai: number; selesai: number; y?: number}
  | {jenis: 'chip'; teks: string; mulai: number; selesai: number; x: number; y: number; warna?: string; putar?: number}
  | {jenis: 'chat'; teks: string; dari: 'aku' | 'dia'; mulai: number; selesai: number; y: number}
  | {jenis: 'lencana'; teks: string; mulai: number; selesai: number; x: number; y: number};

// Tokoh = lapisan PNG transparan (siapkan_lapisan.py) yang bernapas dan berganti pose; kaki jadi jangkar supaya tidak bergeser.
export type Pose = {t: number; src: string; lebar: number; tinggi: number; kaki_x: number};
export type Tokoh = {
  pose: Pose[];
  x: number; // posisi kaki di layar (px)
  y: number; // garis kaki di layar (px)
  skala: number;
  napas: number; // amplitudo skala-Y (0.01 = 1 %)
  balik?: boolean; // cermin kiri-kanan
  masuk?: number; // detik muncul "pop" (bawaan: awal adegan)
  goyang?: number; // px lompatan kecil terus-menerus seperti puppet (bawaan 10; 0 = diam)
};

export type Adegan = {
  id: string;
  tokoh?: Tokoh[];
  gambar: string | null; // null = latar polos (warna)
  warna: string;
  mulai: number;
  selesai: number;
  kamera: {dari: [number, number, number]; ke: [number, number, number]}; // [zoom, geser x (px), geser y (px)]
  tempel: Tempel[];
};

export type Kata = {k: string; m: number; s: number; sorot: boolean};
export type Kartu = {mulai: number; selesai: number; kata: Kata[]};

export type Timeline = {
  fps: number;
  lebar: number;
  tinggi: number;
  durasi: number;
  vo: string;
  label_ai: string;
  adegan: Adegan[];
  teks: Kartu[];
  musik?: {src: string; volume: number};
  bunyi?: {src: string; t: number; volume: number}[];
};

export const CONTOH: Timeline = {fps: 30, lebar: 1080, tinggi: 1920, durasi: 3, vo: '', label_ai: '', adegan: [], teks: []};

const klem = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const PUDAR = 0.25;
const TINTA = '#3B2F2A';
const STABILO = '#FFD84D';

const muncul = (frame: number, fps: number, mulai: number) =>
  spring({frame: frame - Math.round(mulai * fps), fps, config: {damping: 14, stiffness: 160, mass: 0.6}});

const TampilTempel: React.FC<{t: Tempel; detik: number; frame: number; fps: number}> = ({t, detik, frame, fps}) => {
  if (detik < t.mulai || detik > t.selesai + PUDAR) return null;
  const p = muncul(frame, fps, t.mulai);
  const keluar = interpolate(detik, [t.selesai, t.selesai + PUDAR], [1, 0], klem);
  const ambang = Math.sin((detik - t.mulai) * Math.PI * 2 * 0.55) * 7 * Math.min(1, p);
  const dasar: React.CSSProperties = {position: 'absolute', fontFamily, color: TINTA, opacity: keluar * Math.min(1, p * 1.4),
    marginTop: ambang};
  if (t.jenis === 'judul') {
    return (
      <div style={{...dasar, left: 0, right: 0, top: t.y ?? 560, textAlign: 'center', transform: `scale(${0.6 + 0.4 * p})`}}>
        <div style={{display: 'inline-block', background: '#FFF8EC', padding: '36px 60px', borderRadius: 28,
          boxShadow: '0 14px 0 rgba(59,47,42,0.12)', transform: 'rotate(-2deg)'}}>
          <div style={{fontSize: 132, fontWeight: 900, letterSpacing: 2, lineHeight: 1,
            background: `linear-gradient(transparent 58%, ${STABILO} 58%)`}}>{t.teks}</div>
          {t.sub ? <div style={{fontSize: 64, fontWeight: 800, marginTop: 22, opacity: 0.8}}>{t.sub}</div> : null}
        </div>
      </div>
    );
  }
  if (t.jenis === 'chip') {
    return (
      <div style={{...dasar, left: t.x, top: t.y, transform: `translate(-50%, -50%) scale(${p}) rotate(${t.putar ?? 0}deg)`,
        background: t.warna ?? '#FFF8EC', padding: '18px 34px', borderRadius: 999, fontSize: 52, fontWeight: 800,
        whiteSpace: 'nowrap', boxShadow: '0 8px 0 rgba(59,47,42,0.14)'}}>{t.teks}</div>
    );
  }
  if (t.jenis === 'lencana') {
    return (
      <div style={{...dasar, left: t.x, top: t.y, transform: `translate(-50%, -50%) scale(${p})`, background: TINTA,
        color: '#FFF8EC', padding: '14px 30px', borderRadius: 18, fontSize: 50, fontWeight: 900}}>{t.teks}</div>
    );
  }
  const aku = t.dari === 'aku';
  return (
    <div style={{...dasar, top: t.y, left: aku ? undefined : 70, right: aku ? 70 : undefined, maxWidth: 760,
      transform: `translateY(${(1 - p) * 40}px)`, background: aku ? '#DCF5C9' : '#FFFFFF', padding: '26px 36px',
      borderRadius: 34, borderBottomRightRadius: aku ? 8 : 34, borderBottomLeftRadius: aku ? 34 : 8, fontSize: 50,
      fontWeight: 700, lineHeight: 1.25, boxShadow: '0 8px 0 rgba(59,47,42,0.12)'}}>{t.teks}</div>
  );
};

const TampilTokoh: React.FC<{k: Tokoh; detik: number; frame: number; fps: number; awal: number}> = ({k, detik, frame, fps, awal}) => {
  const tMasuk = k.masuk ?? awal;
  if (detik < tMasuk) return null;
  const pop = spring({frame: frame - Math.round(tMasuk * fps), fps, config: {damping: 7, stiffness: 170, mass: 0.6}});
  const lompat = -Math.abs(Math.sin((detik - tMasuk) * Math.PI * 2 * 0.85)) * (k.goyang ?? 10);
  const miring = Math.sin((detik - tMasuk) * Math.PI * 2 * 0.42) * 2.2;
  let i = 0;
  k.pose.forEach((p, j) => {
    if (detik >= p.t) i = j;
  });
  const p = k.pose[i];
  // ganti pose: sedikit "jatuh" (squash) lalu memantul balik
  const pantul = i > 0 ? spring({frame: frame - Math.round(p.t * fps), fps, config: {damping: 9, stiffness: 220, mass: 0.5}}) : 1;
  const tekan = 1 - 0.06 * (1 - pantul);
  const napas = Math.sin(detik * Math.PI * 2 * 0.32);
  const sy = (1 + k.napas * napas) * tekan;
  const sx = (1 - k.napas * 0.5 * napas) * (2 - tekan);
  const ayun = miring;
  const w = p.lebar * k.skala;
  const h = p.tinggi * k.skala;
  return (
    <Img src={staticFile(p.src)} style={{position: 'absolute', width: w, height: h,
      left: k.x - (k.balik ? 1 - p.kaki_x : p.kaki_x) * w, top: k.y - h, transformOrigin: `${(k.balik ? 1 - p.kaki_x : p.kaki_x) * 100}% 100%`,
      transform: `translateY(${lompat}px) scale(${(k.balik ? -sx : sx) * pop}, ${sy * pop}) rotate(${ayun}deg)`}} />
  );
};

const SOBEK = 0.4;

// Tepi sobekan kertas bergerigi yang menyapu dari kiri ke kanan (e = 0..1 lebar layar).
const sobekan = (e: number, lebar: number, tinggi: number, benih: string) => {
  const x = e * lebar;
  const titik: string[] = ['0px 0px'];
  for (let y = 0, i = 0; y <= tinggi; y += 60, i++) {
    titik.push(`${x + (random(`${benih}-${i}`) - 0.5) * 46}px ${y}px`);
  }
  titik.push(`${x}px ${tinggi}px`, `0px ${tinggi}px`);
  return `polygon(${titik.join(', ')})`;
};

// Bulatan cahaya lembut yang melayang pelan (acuan: latar tidak pernah benar-benar diam).
const Bokeh: React.FC<{detik: number; benih: string}> = ({detik, benih}) => (
  <>
    {Array.from({length: 9}).map((_, i) => {
      const r = 18 + random(`${benih}-r${i}`) * 34;
      const x = random(`${benih}-x${i}`) * 1080;
      const y0 = random(`${benih}-y${i}`) * 1300;
      const y = y0 - ((detik * (10 + random(`${benih}-v${i}`) * 16)) % 1400);
      return <div key={i} style={{position: 'absolute', left: x, top: (y + 1400) % 1400, width: r, height: r, borderRadius: '50%',
        background: 'rgba(255,255,255,0.28)'}} />;
    })}
  </>
);

const TampilAdegan: React.FC<{a: Adegan; detik: number; frame: number; fps: number; lebar: number; tinggi: number}> = (
  {a, detik, frame, fps, lebar, tinggi}) => {
  if (detik < a.mulai - SOBEK || detik > a.selesai + SOBEK) return null;
  const e = interpolate(detik, [a.mulai - SOBEK, a.mulai], [-0.08, 1.08], klem);
  const u = interpolate(detik, [a.mulai, a.selesai], [0, 1], klem);
  const [z0, x0, y0] = a.kamera.dari;
  const [z1, x1, y1] = a.kamera.ke;
  const z = z0 + (z1 - z0) * u;
  const x = x0 + (x1 - x0) * u;
  const y = y0 + (y1 - y0) * u;
  return (
    <AbsoluteFill style={{filter: e < 1.08 ? 'drop-shadow(-10px 0 0 #FFF8EC) drop-shadow(-4px 0 6px rgba(59,47,42,0.25))' : undefined}}>
    <AbsoluteFill style={{background: a.warna, clipPath: a.mulai <= 0.01 ? undefined : sobekan(e, lebar, tinggi, a.id)}}>
      {a.gambar ? (
        <Img src={staticFile(a.gambar)} style={{position: 'absolute', width: lebar, height: tinggi, objectFit: 'cover',
          transform: `translate(${x}px, ${y}px) scale(${z})`}} />
      ) : null}
      {(a.tokoh ?? []).map((k, i) => <TampilTokoh key={i} k={k} detik={detik} frame={frame} fps={fps} awal={a.mulai} />)}
      {a.tempel.map((t, i) => <TampilTempel key={i} t={t} detik={detik} frame={frame} fps={fps} />)}
      <Bokeh detik={detik} benih={a.id} />
    </AbsoluteFill>
    </AbsoluteFill>
  );
};

const KartuTeks: React.FC<{k: Kartu; detik: number; frame: number; fps: number}> = ({k, detik, frame, fps}) => {
  if (detik < k.mulai || detik >= k.selesai) return null;
  const p = muncul(frame, fps, k.mulai);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 1440, display: 'flex', justifyContent: 'center'}}>
      <div style={{position: 'relative', maxWidth: 900, background: '#FFF8EC', padding: '34px 46px 30px', borderRadius: 22,
        boxShadow: '0 10px 0 rgba(59,47,42,0.13)', transform: `scale(${0.92 + 0.08 * p}) rotate(-1deg)`, textAlign: 'center',
        fontFamily, fontSize: 64, fontWeight: 800, lineHeight: 1.22, color: TINTA}}>
        <div style={{position: 'absolute', top: -20, left: 40, width: 120, height: 40, background: 'rgba(255,216,77,0.85)',
          transform: 'rotate(-8deg)'}} />
        <div style={{position: 'absolute', top: -20, right: 40, width: 120, height: 40, background: 'rgba(255,216,77,0.85)',
          transform: 'rotate(7deg)'}} />
        {k.kata.map((w, i) => {
          const aktif = detik >= w.m && (i === k.kata.length - 1 ? detik < k.selesai : detik < k.kata[i + 1].m);
          return (
            <span key={i} style={{padding: '0 8px', borderRadius: 10, background: aktif ? STABILO : 'transparent',
              color: w.sorot && !aktif ? '#C2463A' : TINTA}}>
              {w.k}{' '}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const Lily: React.FC<Timeline> = (tl) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const detik = frame / fps;
  return (
    <AbsoluteFill style={{background: '#F8E6D8'}}>
      {tl.adegan.map((a) => <TampilAdegan key={a.id} a={a} detik={detik} frame={frame} fps={fps} lebar={tl.lebar}
        tinggi={tl.tinggi} />)}
      {tl.teks.map((k, i) => <KartuTeks key={i} k={k} detik={detik} frame={frame} fps={fps} />)}
      {tl.label_ai ? (
        <div style={{position: 'absolute', top: 70, right: 50, fontFamily, fontSize: 30, fontWeight: 700, color: TINTA,
          opacity: 0.55, background: 'rgba(255,248,236,0.7)', padding: '8px 18px', borderRadius: 999}}>{tl.label_ai}</div>
      ) : null}
      {tl.vo ? <Audio src={staticFile(tl.vo)} /> : null}
      {tl.musik ? <Audio src={staticFile(tl.musik.src)} volume={tl.musik.volume} loop /> : null}
      {(tl.bunyi ?? []).map((b, i) => (
        <Sequence key={i} from={Math.max(0, Math.round(b.t * fps))} durationInFrames={Math.round(3 * fps)}>
          <Audio src={staticFile(b.src)} volume={b.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
