"use client";
import React from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts';
import { Card, CardHeader, CardContent } from '../ui/Card';

interface Props {
  regressionCount: number;
  classificationCount: number;
}

export default function TaskBreakdownChart({ regressionCount, classificationCount }: Props) {
  if (regressionCount === 0 && classificationCount === 0) {
    return (
      <Card className="h-full flex items-center justify-center min-h-[300px]">
        <p className="text-text-muted">No experiments available.</p>
      </Card>
    );
  }

  const data = [
    { name: 'Regression', value: regressionCount },
    { name: 'Classification', value: classificationCount }
  ].filter(d => d.value > 0);

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="py-4 border-b border-border/50">
        <h3 className="text-text-primary font-medium">Task Breakdown</h3>
      </CardHeader>
      <CardContent className="flex-1 p-4 min-h-[300px]">
        <div className="h-full w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={80}
                paddingAngle={5}
                dataKey="value"
                stroke="none"
              >
                {data.map((entry, index) => (
                  <Cell 
                    key={`cell-${index}`} 
                    fill={entry.name === 'Regression' ? 'var(--primary)' : 'var(--accent)'} 
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ backgroundColor: 'var(--surface-elevated)', border: '1px solid var(--border)', borderRadius: '0.5rem' }}
                itemStyle={{ color: 'var(--text-primary)' }}
                cursor={false}
              />
              <Legend verticalAlign="bottom" height={36} iconType="circle" />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
