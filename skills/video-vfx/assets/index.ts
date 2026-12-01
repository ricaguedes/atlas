// Efeitos VFX por nome do campo `vfx` do shotlist: kebab -> PascalCase (recorte-pessoa -> RecortePessoa). Cada um recebe
// {plano, children} (children = o plano já renderizado). `track:<alvo>` -> Track (alvo lido do plano). Usa ../tema e ../motion.
export {RecortePessoa, TextoAtras, TrocaFundo, Sticker, Pessoa} from './Recorte';
export {Track, usarTrack} from './Track';
export {Parallax} from './Parallax';
export {MatchMove, cameraEm} from './MatchMove';
export {ReenquadroRosto} from './ReenquadroRosto';
export {MaoPalma, MaoDedos, MaoTraco, useMao} from './Mao';
export * from './vfx';
