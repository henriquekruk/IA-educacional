'use client';

import { useEffect, useState } from 'react';
import { useAuthStore } from '@/lib/store';
import { studentsAPI, assessmentsAPI } from '@/lib/api';

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const [stats, setStats] = useState({
    totalStudents: 0,
    totalAssessments: 0,
    pendingGrades: 0,
  });

  useEffect(() => {
    const loadStats = async () => {
      try {
        const [studentsRes, assessmentsRes] = await Promise.all([
          studentsAPI.list({ page_size: 1 }),
          assessmentsAPI.list({ page_size: 1 }),
        ]);
        
        setStats({
          totalStudents: studentsRes.data.total || 0,
          totalAssessments: assessmentsRes.data.total || 0,
          pendingGrades: 0, // Implementar lógica
        });
      } catch (error) {
        console.error('Erro ao carregar estatísticas:', error);
      }
    };

    loadStats();
  }, []);

  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold text-gray-900 mb-8">
        Bem-vindo, {user?.full_name}!
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="card bg-gradient-to-br from-blue-500 to-blue-600 text-white">
          <h3 className="text-lg font-semibold mb-2">Total de Alunos</h3>
          <p className="text-4xl font-bold">{stats.totalStudents}</p>
        </div>

        <div className="card bg-gradient-to-br from-green-500 to-green-600 text-white">
          <h3 className="text-lg font-semibold mb-2">Avaliações</h3>
          <p className="text-4xl font-bold">{stats.totalAssessments}</p>
        </div>

        <div className="card bg-gradient-to-br from-orange-500 to-orange-600 text-white">
          <h3 className="text-lg font-semibold mb-2">Notas Pendentes</h3>
          <p className="text-4xl font-bold">{stats.pendingGrades}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card">
          <h2 className="text-xl font-bold mb-4">Ações Rápidas</h2>
          <div className="space-y-2">
            <a href="/students" className="block btn btn-primary">
              Gerenciar Alunos
            </a>
            <a href="/assessments" className="block btn btn-primary">
              Gerenciar Avaliações
            </a>
            <a href="/chat" className="block btn btn-primary">
              Chat com IA
            </a>
          </div>
        </div>

        <div className="card">
          <h2 className="text-xl font-bold mb-4">Últimas Atualizações</h2>
          <p className="text-gray-600">Nenhuma atualização recente</p>
        </div>
      </div>
    </div>
  );
}

