import React, { memo, useMemo, useState } from 'react'

export interface ChartLegendItem {
  label: string
  color: string
}

export interface ChartContainerProps {
  title?: string
  subtitle?: string
  legends?: ChartLegendItem[]
  children: React.ReactNode
  height?: number
  action?: React.ReactNode
}

export const ChartContainer: React.FC<ChartContainerProps> = memo(({
  title,
  subtitle,
  legends,
  children,
  height = 240,
  action,
}) => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)', width: '100%' }}>
      {(title || subtitle || legends || action) && (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            {title && <div style={{ fontWeight: 600, fontSize: '1rem', color: 'var(--text-primary)' }}>{title}</div>}
            {subtitle && <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{subtitle}</div>}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            {legends && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', fontSize: '0.8rem' }}>
                {legends.map((l) => (
                  <span key={l.label} style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: 'var(--text-secondary)' }}>
                    <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: l.color }} />
                    {l.label}
                  </span>
                ))}
              </div>
            )}
            {action}
          </div>
        </div>
      )}
      <div style={{ width: '100%', height: `${height}px`, position: 'relative' }}>{children}</div>
    </div>
  )
})

ChartContainer.displayName = 'ChartContainer'

export interface MiniSparklineProps {
  data: number[]
  color?: string
  width?: number
  height?: number
}

export const MiniSparkline: React.FC<MiniSparklineProps> = memo(({
  data,
  color = '#6366f1',
  width = 68,
  height = 24,
}) => {
  const points = useMemo(() => {
    if (!data || data.length < 2) return null
    const min = Math.min(...data)
    const max = Math.max(...data)
    const range = max - min || 1

    return data
      .map((val, idx) => {
        const x = (idx / (data.length - 1)) * (width - 4) + 2
        const y = height - 3 - ((val - min) / range) * (height - 6)
        return `${x},${y}`
      })
      .join(' ')
  }, [data, width, height])

  if (!points) return null

  return (
    <svg width={width} height={height} style={{ overflow: 'visible' }}>
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={points}
      />
    </svg>
  )
})

MiniSparkline.displayName = 'MiniSparkline'

export interface LineChartProps {
  data: { label: string; value: number; secondaryValue?: number }[]
  color?: string
  secondaryColor?: string
  height?: number
  unit?: string
}

export const LineChart: React.FC<LineChartProps> = memo(({
  data,
  color = '#6366f1',
  secondaryColor = '#06b6d4',
  height = 200,
  unit = '%',
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null)

  const padding = 30
  const width = 500
  const minVal = 0
  const maxVal = 100

  const getX = (idx: number) => padding + (idx / (data.length - 1)) * (width - 2 * padding)
  const getY = (val: number) => height - padding - ((val - minVal) / (maxVal - minVal)) * (height - 2 * padding)

  const { points, areaPoints, secondaryPoints, hasSecondary, coords } = useMemo(() => {
    if (!data || data.length === 0) {
      return { points: '', areaPoints: '', secondaryPoints: '', hasSecondary: false, coords: [] }
    }
    const pts = data.map((d, i) => `${getX(i)},${getY(d.value)}`).join(' ')
    const area = `${getX(0)},${height - padding} ` + pts + ` ${getX(data.length - 1)},${height - padding}`
    const hasSec = data.some((d) => d.secondaryValue !== undefined)
    const sec = hasSec
      ? data.map((d, i) => `${getX(i)},${getY(d.secondaryValue || 0)}`).join(' ')
      : ''
    const calculatedCoords = data.map((d, i) => ({
      cx: getX(i),
      cy: getY(d.value),
      label: d.label,
      value: d.value,
      secondaryValue: d.secondaryValue,
    }))

    return { points: pts, areaPoints: area, secondaryPoints: sec, hasSecondary: hasSec, coords: calculatedCoords }
  }, [data, height])

  if (!data || data.length === 0) return <div>No chart data</div>

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', height: '100%', overflow: 'visible' }}
        preserveAspectRatio="none"
      >
        <defs>
          <linearGradient id="lineGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.32" />
            <stop offset="100%" stopColor={color} stopOpacity="0.0" />
          </linearGradient>
        </defs>

        {/* Horizontal gridlines */}
        {[0, 25, 50, 75, 100].map((val) => (
          <line
            key={val}
            x1={padding}
            y1={getY(val)}
            x2={width - padding}
            y2={getY(val)}
            stroke="var(--border-subtle)"
            strokeDasharray="4 4"
            strokeWidth="1"
          />
        ))}

        {/* Gradient fill */}
        <polygon points={areaPoints} fill="url(#lineGrad)" />

        {/* Secondary benchmark line */}
        {hasSecondary && (
          <polyline
            fill="none"
            stroke={secondaryColor}
            strokeWidth="2"
            strokeDasharray="4 4"
            points={secondaryPoints}
          />
        )}

        {/* Primary trajectory line */}
        <polyline
          fill="none"
          stroke={color}
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={points}
        />

        {/* Data points */}
        {coords.map((c, i) => {
          const isHovered = hoveredIdx === i

          return (
            <g key={c.label} onMouseEnter={() => setHoveredIdx(i)} onMouseLeave={() => setHoveredIdx(null)}>
              <circle
                cx={c.cx}
                cy={c.cy}
                r={isHovered ? 6 : 4}
                fill="var(--bg-surface)"
                stroke={color}
                strokeWidth="2.5"
                style={{ cursor: 'pointer', transition: 'r 0.15s' }}
              />
              <text
                x={c.cx}
                y={height - 8}
                fontSize="10"
                fill="var(--text-muted)"
                textAnchor="middle"
              >
                {c.label}
              </text>
            </g>
          )
        })}
      </svg>

      {/* Floating hover badge */}
      {hoveredIdx !== null && coords[hoveredIdx] && (
        <div
          style={{
            position: 'absolute',
            top: '8px',
            right: '8px',
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-default)',
            padding: '4px 10px',
            borderRadius: '6px',
            fontSize: '0.78rem',
            fontWeight: 600,
            color: 'var(--text-primary)',
            boxShadow: 'var(--shadow-md)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <span>{coords[hoveredIdx].label}</span>
          <span style={{ color: color }}>Score: {coords[hoveredIdx].value}{unit}</span>
          {coords[hoveredIdx].secondaryValue !== undefined && (
            <span style={{ color: secondaryColor }}>Target: {coords[hoveredIdx].secondaryValue}{unit}</span>
          )}
        </div>
      )}
    </div>
  )
})

LineChart.displayName = 'LineChart'

export interface BarChartProps {
  data: { label: string; value: number; color?: string }[]
  height?: number
  unit?: string
}

export const BarChart: React.FC<BarChartProps> = memo(({
  data,
  height = 200,
  unit = '%',
}) => {
  const maxVal = 100
  return (
    <div style={{ width: '100%', height: `${height}px`, display: 'flex', alignItems: 'flex-end', gap: '1rem', padding: '1rem 0' }}>
      {data.map((d) => {
        const barHeight = Math.min(100, (d.value / maxVal) * 100)
        return (
          <div
            key={d.label}
            style={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              height: '100%',
              justifyContent: 'flex-end',
              gap: '6px',
            }}
          >
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              {d.value}{unit}
            </span>
            <div
              style={{
                width: '100%',
                maxWidth: '40px',
                height: `${barHeight}%`,
                backgroundColor: d.color || 'var(--primary)',
                borderRadius: '6px 6px 0 0',
                transition: 'height 0.4s ease',
              }}
            />
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '100%' }}>
              {d.label}
            </span>
          </div>
        )
      })}
    </div>
  )
})

BarChart.displayName = 'BarChart'

export interface DonutChartProps {
  segments: { label: string; value: number; color: string }[]
  size?: number
  centerLabel?: string
  centerValue?: string | number
}

export const DonutChart: React.FC<DonutChartProps> = memo(({
  segments,
  size = 180,
  centerLabel,
  centerValue,
}) => {
  const total = useMemo(() => segments.reduce((sum, s) => sum + s.value, 0) || 1, [segments])
  const strokeWidth = 24
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius

  const renderedSegments = useMemo(() => {
    let currentAngle = 0
    return segments.map((seg) => {
      const strokeLength = (seg.value / total) * circumference
      const strokeDashoffset = -currentAngle
      currentAngle += strokeLength
      return {
        label: seg.label,
        color: seg.color,
        strokeLength,
        strokeDashoffset,
      }
    })
  }, [segments, total, circumference])

  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', position: 'relative', width: `${size}px`, height: `${size}px`, margin: '0 auto' }}>
      <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
        {renderedSegments.map((seg) => (
          <circle
            key={seg.label}
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={seg.color}
            strokeWidth={strokeWidth}
            strokeDasharray={`${seg.strokeLength} ${circumference}`}
            strokeDashoffset={seg.strokeDashoffset}
            fill="none"
          />
        ))}
      </svg>
      {(centerLabel || centerValue) && (
        <div style={{ position: 'absolute', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center' }}>
          {centerValue && <span style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' }}>{centerValue}</span>}
          {centerLabel && <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>{centerLabel}</span>}
        </div>
      )}
    </div>
  )
})

DonutChart.displayName = 'DonutChart'

export interface RadarChartProps {
  skills: { name: string; score: number; target: number }[]
  size?: number
}

export const RadarChart: React.FC<RadarChartProps> = memo(({
  skills,
}) => {
  const count = skills.length
  const width = 520
  const height = 330
  const center = { x: width / 2, y: 165 }
  const maxRadius = 105

  const getCoordinates = (angleIndex: number, valueRatio: number) => {
    const angle = (Math.PI * 2 / count) * angleIndex - Math.PI / 2
    const r = maxRadius * valueRatio
    return {
      x: center.x + r * Math.cos(angle),
      y: center.y + r * Math.sin(angle),
    }
  }

  // Format label per axis position
  const getLabelConfig = (name: string, index: number) => {
    switch (index) {
      case 0: // Top: Technical Depth
        return {
          lines: [name],
          anchor: 'middle' as const,
          xOffset: 0,
          yOffset: -22,
        }
      case 1: // Top-Right: Problem Solving
        return {
          lines: [name],
          anchor: 'start' as const,
          xOffset: 16,
          yOffset: -6,
        }
      case 2: // Bottom-Right: Confidence & Presence
        return {
          lines: name.includes('&')
            ? [name.split('&')[0].trim() + ' &', name.split('&')[1].trim()]
            : [name],
          anchor: 'start' as const,
          xOffset: 16,
          yOffset: 2,
        }
      case 3: // Bottom: Clarity & Structure
        return {
          lines: [name],
          anchor: 'middle' as const,
          xOffset: 0,
          yOffset: 24,
        }
      case 4: // Bottom-Left: Behavioral & Leadership
        return {
          lines: name.includes('&')
            ? [name.split('&')[0].trim() + ' &', name.split('&')[1].trim()]
            : [name],
          anchor: 'end' as const,
          xOffset: -16,
          yOffset: 2,
        }
      case 5: // Top-Left: Communication & Conciseness
        return {
          lines: name.includes('&')
            ? [name.split('&')[0].trim() + ' &', name.split('&')[1].trim()]
            : [name],
          anchor: 'end' as const,
          xOffset: -16,
          yOffset: -6,
        }
      default:
        return {
          lines: [name],
          anchor: 'middle' as const,
          xOffset: 0,
          yOffset: 0,
        }
    }
  }

  const { scorePoints, targetPoints, concentricPolygons, axes, targetNodes, candidateNodes } = useMemo(() => {
    const sPts = skills
      .map((s, i) => {
        const { x, y } = getCoordinates(i, s.score / 100)
        return `${x},${y}`
      })
      .join(' ')

    const tPts = skills
      .map((s, i) => {
        const { x, y } = getCoordinates(i, s.target / 100)
        return `${x},${y}`
      })
      .join(' ')

    const polys = [0.25, 0.5, 0.75, 1.0].map((ratio) => {
      const poly = Array.from({ length: count })
        .map((_, i) => {
          const { x, y } = getCoordinates(i, ratio)
          return `${x},${y}`
        })
        .join(' ')
      return { ratio, poly }
    })

    const ax = Array.from({ length: count }).map((_, i) => {
      const { x, y } = getCoordinates(i, 1.0)
      return { x, y, index: i }
    })

    const tNodes = skills.map((s, i) => {
      const { x, y } = getCoordinates(i, s.target / 100)
      return { name: s.name, x, y }
    })

    const cNodes = skills.map((s, i) => {
      const nodeCoord = getCoordinates(i, s.score / 100)
      const vertexCoord = getCoordinates(i, 1.0)
      const labelConfig = getLabelConfig(s.name, i)
      const labelX = vertexCoord.x + labelConfig.xOffset
      const labelY = vertexCoord.y + labelConfig.yOffset
      return {
        name: s.name,
        nodeCoord,
        labelConfig,
        labelX,
        labelY,
      }
    })

    return {
      scorePoints: sPts,
      targetPoints: tPts,
      concentricPolygons: polys,
      axes: ax,
      targetNodes: tNodes,
      candidateNodes: cNodes,
    }
  }, [skills, count])

  return (
    <div style={{ width: '100%', maxWidth: '520px', margin: '0 auto', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: '100%', height: 'auto', maxHeight: '330px', overflow: 'visible' }}
      >
        {/* Background concentric polygons */}
        {concentricPolygons.map(({ ratio, poly }) => (
          <polygon
            key={ratio}
            points={poly}
            fill={ratio === 1.0 ? 'var(--bg-surface-elevated, rgba(0,0,0,0.02))' : 'none'}
            stroke="var(--border-default)"
            strokeWidth={ratio === 1.0 ? '1.5' : '1'}
            strokeDasharray={ratio < 1 ? '3 3' : 'none'}
          />
        ))}

        {/* Axes */}
        {axes.map((ax) => (
          <line
            key={ax.index}
            x1={center.x}
            y1={center.y}
            x2={ax.x}
            y2={ax.y}
            stroke="var(--border-default)"
            strokeWidth="1"
          />
        ))}

        {/* Target Benchmark Polygon (Senior Target) */}
        <polygon
          points={targetPoints}
          fill="rgba(6, 182, 212, 0.08)"
          stroke="#06b6d4"
          strokeWidth="1.5"
          strokeDasharray="4 4"
        />

        {/* Candidate Score Polygon */}
        <polygon
          points={scorePoints}
          fill="rgba(91, 91, 247, 0.22)"
          stroke="var(--primary, #5B5BF7)"
          strokeWidth="2"
        />

        {/* Target Benchmark Nodes */}
        {targetNodes.map((tn) => (
          <circle
            key={`target-${tn.name}`}
            cx={tn.x}
            cy={tn.y}
            r="3"
            fill="#06b6d4"
          />
        ))}

        {/* Candidate Score Nodes & Axis Labels */}
        {candidateNodes.map((cn) => (
          <g key={cn.name}>
            {/* Candidate Node Point */}
            <circle
              cx={cn.nodeCoord.x}
              cy={cn.nodeCoord.y}
              r="4"
              fill="var(--primary, #5B5BF7)"
              stroke="var(--bg-surface, #ffffff)"
              strokeWidth="1.5"
            />

            {/* Axis Label */}
            <text
              x={cn.labelX}
              y={cn.labelY}
              fontSize="11.5"
              fontWeight="600"
              fill="var(--text-primary)"
              textAnchor={cn.labelConfig.anchor}
              dominantBaseline="middle"
              style={{
                letterSpacing: '-0.01em',
                userSelect: 'none',
                fontFamily: 'var(--font-sans, system-ui, -apple-system, sans-serif)',
              }}
            >
              {cn.labelConfig.lines.length === 1 ? (
                cn.labelConfig.lines[0]
              ) : (
                cn.labelConfig.lines.map((line, lineIdx) => (
                  <tspan
                    key={lineIdx}
                    x={cn.labelX}
                    dy={lineIdx === 0 ? '-0.55em' : '1.2em'}
                  >
                    {line}
                  </tspan>
                ))
              )}
            </text>
          </g>
        ))}
      </svg>

      {/* Legend below the radar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          gap: 'var(--space-5)',
          marginTop: 'var(--space-3)',
          paddingTop: 'var(--space-2)',
          borderTop: '1px solid var(--border-subtle)',
          width: '100%',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
          <span
            style={{
              width: '14px',
              height: '3px',
              backgroundColor: 'var(--primary)',
              borderRadius: '2px',
              display: 'inline-block',
            }}
          />
          <span>Candidate Score (Solid)</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.76rem', color: 'var(--text-secondary)' }}>
          <span
            style={{
              width: '14px',
              height: '0',
              borderTop: '2px dashed #06b6d4',
              display: 'inline-block',
            }}
          />
          <span>Senior Benchmark (Dashed)</span>
        </div>
      </div>
    </div>
  )
})

RadarChart.displayName = 'RadarChart'
