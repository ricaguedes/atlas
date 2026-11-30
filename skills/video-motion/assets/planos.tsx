// Planos `motion` feitos à mão. O padrão (fundo + texto_tela) cobre título simples; para cena com Counter, LowerThird, Marker, formas etc.,
// escreva o componente aqui e registre pelo id do plano. Ele recebe o frame local do plano (0 = início do plano).
import React from 'react';
import type {Plano} from './contrato';

export type PlanoMotionProps = {plano: Plano; duracao: number; atraso: number; saida: boolean};

export const PLANOS: Record<string, React.FC<PlanoMotionProps>> = {
  // p02: ({plano}) => <SafeArea><Counter to={49} currency /></SafeArea>,
};
