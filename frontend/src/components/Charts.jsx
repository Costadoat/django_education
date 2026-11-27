import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, PolarAngleAxis, PolarGrid, PolarRadiusAxis,
  Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'

const ELEVE = '#4087c4'
const CLASSE = '#b3b5c6'

/** Données {labels, eleve, classe} -> tableau de lignes pour recharts. */
export function enLignes({ labels, eleve, classe }) {
  return labels.map((label, i) => ({ label, eleve: eleve[i] ?? 0, classe: classe?.[i] ?? 0 }))
}

export function RadarComparaison({ data }) {
  return (
    <div className="chart-box">
      <ResponsiveContainer>
        <RadarChart data={enLignes(data)}>
          <PolarGrid />
          <PolarAngleAxis dataKey="label" />
          <PolarRadiusAxis domain={[0, 5]} tickCount={6} />
          <Radar isAnimationActive={false} name="Moi" dataKey="eleve" stroke={ELEVE} fill={ELEVE} fillOpacity={0.35} />
          <Radar isAnimationActive={false} name="Classe" dataKey="classe" stroke={CLASSE} fill={CLASSE} fillOpacity={0.15} />
          <Legend />
          <Tooltip />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function BarresComparaison({ data }) {
  return (
    <div className="chart-box">
      <ResponsiveContainer>
        <BarChart data={enLignes(data)}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" />
          <YAxis domain={[0, 5]} />
          <Tooltip />
          <Legend />
          <Bar isAnimationActive={false} name="Moi" dataKey="eleve" fill={ELEVE} />
          <Bar isAnimationActive={false} name="Classe" dataKey="classe" fill={CLASSE} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function CourbeNotes({ points }) {
  return (
    <div className="chart-box">
      <ResponsiveContainer>
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" />
          <YAxis domain={[0, 5]} />
          <Tooltip />
          <Line isAnimationActive={false} type="monotone" dataKey="value" name="Note" stroke={ELEVE} strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Courbe générique pour les TP interactifs : séries [{name, color, points:[{x,y}]}]. */
export function CourbesXY({ series, xLabel, yLabel, logX = false, height = 340 }) {
  const lignes = {}
  series.forEach((s) => s.points.forEach((p) => {
    lignes[p.x] = { ...(lignes[p.x] || { x: p.x }), [s.name]: p.y }
  }))
  const data = Object.values(lignes).sort((a, b) => a.x - b.x)
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="x" type="number" scale={logX ? 'log' : 'linear'} domain={['auto', 'auto']}
                 tickFormatter={(v) => Number(v.toPrecision(3))} label={{ value: xLabel, position: 'insideBottom', offset: -4 }} />
          <YAxis domain={['auto', 'auto']} tickFormatter={(v) => Number(v.toPrecision(3))}
                 label={{ value: yLabel, angle: -90, position: 'insideLeft' }} />
          <Tooltip formatter={(v) => Number(v).toPrecision(4)} labelFormatter={(v) => `${xLabel} = ${Number(v).toPrecision(4)}`} />
          <Legend />
          {series.map((s) => (
            <Line key={s.name} type="monotone" dataKey={s.name} stroke={s.color} dot={false}
                  strokeWidth={2} isAnimationActive={false} connectNulls />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
