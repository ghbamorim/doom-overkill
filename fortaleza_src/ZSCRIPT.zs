version "4.12"

#include "musicas.zs"

// =====================================================================
//  FORTALEZA ANTIGA  -  o Doomguy pacifista
//  - Sem armas, sem soco, sem chute. O dano recebido é bem reduzido.
//  - Ao ficar ENCURRALADO, a barra de RAIVA enche. Quando chega a 100:
//    FÚRIA = berserk, imortal, SSG + minigun + lança-foguetes, munição infinita
//    (com Brutal Doom: também soco/chute/fatalities).
//  Funciona com e sem o Brutal Doom (detecta as classes em tempo de execução).
// =====================================================================


// ---------------------------------------------------------------------
// "Arma" de mãos vazias: não ataca.
// ---------------------------------------------------------------------
class MaosVazias : Weapon
{
	Default
	{
		Weapon.SelectionOrder 99999;
		Weapon.SlotNumber 0;
		Tag "Maos vazias";
		+WEAPON.CHEATNOTWEAPON
		+WEAPON.NOALERT
		+WEAPON.NO_AUTO_SWITCH
		+WEAPON.DONTBOB
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
	}
	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	Ready:
		TNT1 A 1 A_WeaponReady(WRF_NOFIRE);
		Loop;
	Deselect:
		TNT1 A 1 A_Lower(18);
		Loop;
	Select:
		TNT1 A 1 A_Raise(18);
		Loop;
	Fire:
		TNT1 A 1;
		Goto Ready;
	}
}

// ---------------------------------------------------------------------
// Ponto onde o "diretor" faz surgir hordas.
// ---------------------------------------------------------------------
class PontoDeHorda : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+DONTSPLASH
		+NOINTERACTION
		RenderStyle "None";
	}
	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	}
}

// ---------------------------------------------------------------------
// Controle de raiva/fúria, carregado pelo jogador.
// ---------------------------------------------------------------------
class FuriaControle : Inventory
{
	const FURIA_DURACAO   = 35 * 22;   // 22 segundos de fúria
	const DANO_FATOR      = 0.07;      // só 7% do dano chega ao jogador
	const DANO_MAX_HIT    = 2;         // no máximo 2 de vida por golpe
	const RAIO_PERTO      = 288;
	const PRIMEIRA_RAIVA  = 0.3;       // na 1ª vez a raiva sobe a 30% da velocidade
	const BALAS_TRAVADA   = 120;       // munição do disparo travado da minigun
	const FOGUETES_TRAVADA = 15;       // munição do disparo travado do lança-foguetes
	const AGARRAR_TEMPO   = 35 * 3;    // tempo tentando agarrar no início da fúria

	double raiva;          // 0..100
	int    furiaTics;
	int    furiaExtra;     // tempo extra esperando terminar golpe/gatilho
	bool   emFuria;
	int    furias;         // quantas fúrias já aconteceram
	double acumulo;        // fração de dano acumulada
	int    perto;          // demônios por perto (cache)
	int    bloqueadas;     // direções bloqueadas (0..8)
	int    carencia;       // tics sem ganhar raiva após a fúria
	bool   brutal;
	int    agarrarTics;
	Weapon travada;        // arma com o gatilho preso
	int    travadaTics;
	bool   jaTravou;       // o gatilho já travou nesta fúria (só trava uma vez)

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE
		+INVENTORY.UNTOSSABLE
		+INVENTORY.UNCLEARABLE
	}

	static clearscope bool TemBrutalDoom()
	{
		String nome = "Melee_Attacks";
		class<Actor> c = nome;
		return c != null;
	}

	static void DarItem(Actor a, String nome, int qtd = 1)
	{
		class<Inventory> c = (class<Inventory>)(Name(nome));
		if (c) a.GiveInventory(c, qtd);
	}

	static void TirarItem(Actor a, String nome)
	{
		class<Inventory> c = (class<Inventory>)(Name(nome));
		if (c) a.TakeInventory(c, 0x7FFFFFFF);
	}

	String NomeMaos()    { return brutal ? "Melee_Attacks" : "Fist"; }
	String NomeMinigun() { return brutal ? "MiniGun" : "Chaingun"; }
	String NomeFoguete() { return brutal ? "Rocket_Launcher" : "RocketLauncher"; }
	String NomeSSG()     { return brutal ? "SSG" : "SuperShotgun"; }

	override void AttachToOwner(Actor other)
	{
		Super.AttachToOwner(other);
		brutal = TemBrutalDoom();
	}

	double MultRaiva() { return furias == 0 ? PRIMEIRA_RAIVA : 1.0; }

	// ----- dano reduzido / imortalidade -----
	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		if (!passive || damage <= 0 || !owner) return;
		if (emFuria)
		{
			newdamage = 0;
			return;
		}
		// apanhar enquanto cercado também alimenta a raiva
		if (perto >= 3 && carencia <= 0) raiva += damage * 0.5 * MultRaiva();

		acumulo += damage * DANO_FATOR;
		int d = int(acumulo);
		acumulo -= d;
		if (d > DANO_MAX_HIT) d = DANO_MAX_HIT;
		// nunca morre no modo pacifista: perto do fim, a raiva explode
		if (owner.health - d <= 10)
		{
			d = max(0, owner.health - 10);
			raiva = 100;
		}
		newdamage = d;
	}

	override void DoEffect()
	{
		Super.DoEffect();
		let pm = PlayerPawn(owner);
		if (!pm || !pm.player || pm.health <= 0) return;
		if (!(level.MapName ~== "FORTE01")) return;

		if (emFuria) TickFuria(pm);
		else TickPacifico(pm);
	}

	// ----- modo pacifista -----
	void TickPacifico(PlayerPawn pm)
	{
		GarantirMaos(pm);
		if (brutal) LimparFichasBrutal(pm);

		if (level.time % 4 == 0) MedirCerco(pm);

		if (carencia > 0)
		{
			carencia--;
			raiva = max(0., raiva - 0.5);
			return;
		}

		if (perto >= 3)
		{
			double ganho = 0.035 * perto;
			if (bloqueadas >= 5) ganho *= 3.5;
			else if (bloqueadas >= 3) ganho *= 1.8;
			raiva += ganho * MultRaiva();
		}
		else
		{
			raiva -= 0.12;
		}
		raiva = clamp(raiva, 0., 100.);

		if (raiva >= 100.) IniciarFuria(pm);
	}

	// Tira as "fichas" do Brutal Doom que disparam chute, granada, agarrão etc.
	void LimparFichasBrutal(PlayerPawn pm)
	{
		Inventory i = pm.Inv;
		while (i)
		{
			Inventory prox = i.Inv;
			String n = i.GetClassName();
			if (n ~== "Kicking" || n ~== "TossGrenade" || n ~== "PressedUse" || n.IndexOf("GrabbedA") == 0)
				i.Destroy();
			i = prox;
		}
	}

	void MedirCerco(PlayerPawn pm)
	{
		perto = 0;
		let it = BlockThingsIterator.Create(pm, RAIO_PERTO + 64);
		while (it.Next())
		{
			let m = it.thing;
			if (m && m != pm && m.bIsMonster && m.health > 0 && !m.bFriendly && pm.Distance2D(m) < RAIO_PERTO)
				perto++;
		}
		bloqueadas = 0;
		if (perto < 2) return;
		for (int i = 0; i < 8; i++)
		{
			FLineTraceData d;
			pm.LineTrace(pm.angle + i * 45, 100, 0, 0, pm.height * 0.5, 0, 0, d);
			if (d.HitType == TRACE_HitWall)
				bloqueadas++;
			else if (d.HitType == TRACE_HitActor && d.HitActor && d.HitActor.bIsMonster && d.HitActor.health > 0)
				bloqueadas++;
		}
	}

	void GarantirMaos(PlayerPawn pm)
	{
		let maos = Weapon(pm.FindInventory("MaosVazias"));
		bool temOutras = false;
		for (Inventory i = pm.Inv; i; i = i.Inv)
		{
			if (i is "Weapon" && !(i is "MaosVazias")) { temOutras = true; break; }
		}
		if (!maos || temOutras || pm.player.ReadyWeapon != maos)
		{
			if (pm.player.PendingWeapon != maos || temOutras || !maos)
				ResetarArmas(pm);
		}
	}

	// Remove todas as armas e coloca as mãos vazias.
	void ResetarArmas(PlayerPawn pm)
	{
		if (!pm.FindInventory("MaosVazias")) pm.GiveInventory("MaosVazias", 1);
		let maos = Weapon(pm.FindInventory("MaosVazias"));
		pm.player.ReadyWeapon = null;
		Inventory i = pm.Inv;
		while (i)
		{
			Inventory prox = i.Inv;
			if (i is "Weapon" && i != maos) i.Destroy();
			i = prox;
		}
		PSprite psp = pm.player.psprites;
		while (psp)
		{
			PSprite prox = psp.Next;
			if (psp.ID != PSP_WEAPON) psp.SetState(null);
			psp = prox;
		}
		pm.player.PendingWeapon = maos;
		pm.BringUpWeapon();
		pm.player.camera = pm;
	}

	Weapon ArmaPorNome(PlayerPawn pm, String nome)
	{
		class<Inventory> c = (class<Inventory>)(Name(nome));
		return c ? Weapon(pm.FindInventory(c)) : null;
	}

	// ----- fúria -----
	void IniciarFuria(PlayerPawn pm)
	{
		emFuria = true;
		furias++;
		furiaTics = FURIA_DURACAO;
		furiaExtra = 0;
		raiva = 100;
		travada = null;
		jaTravou = false;
		if (pm.health < 100) pm.A_SetHealth(100);
		if (brutal) LimparFichasBrutal(pm);

		pm.GiveInventory("PowerStrength", 1);
		DarMunicaoInfinita(pm);

		DarItem(pm, NomeMinigun());
		DarItem(pm, NomeFoguete());
		DarItem(pm, NomeSSG());
		DarItem(pm, NomeMaos());
		EncherMunicao(pm);

		// começa com as mãos: tenta agarrar o demônio mais próximo
		let maos = ArmaPorNome(pm, NomeMaos());
		if (maos) TrocarArmaNaHora(pm, maos);
		agarrarTics = AGARRAR_TEMPO;

		pm.A_StartSound("misc/powerup", CHAN_AUTO, CHANF_DEFAULT, 1.0, ATTN_NONE);
		pm.A_StartSound("*pain100", CHAN_VOICE);
		pm.A_Print("\cgCHEGA!  A RAIVA EXPLODIU!", 3);
	}

	// Troca de arma imediata (sem esperar a animação de abaixar as mãos vazias).
	void TrocarArmaNaHora(PlayerPawn pm, Weapon w)
	{
		pm.player.ReadyWeapon = null;
		let vazias = pm.FindInventory("MaosVazias");
		if (vazias) vazias.Destroy();
		PSprite psp = pm.player.psprites;
		while (psp)
		{
			PSprite prox = psp.Next;
			if (psp.ID != PSP_WEAPON) psp.SetState(null);
			psp = prox;
		}
		pm.player.PendingWeapon = w;
		pm.BringUpWeapon();
	}

	void DarMunicaoInfinita(PlayerPawn pm)
	{
		pm.GiveInventory("PowerInfiniteAmmo", 1);
		let inf = Powerup(pm.FindInventory("PowerInfiniteAmmo"));
		if (inf) inf.EffectTics = furiaTics + 35 * 40;
	}

	// Recarrega só a munição das armas da fúria (não mexe em fichas do Brutal Doom,
	// como o MeatAmmo do imp agarrado).
	void EncherMunicao(PlayerPawn pm)
	{
		static const String ARMAS_VANILLA[] = { "Chaingun", "RocketLauncher", "SuperShotgun" };
		static const String ARMAS_BRUTAL[]  = { "MiniGun", "Rocket_Launcher", "SSG" };
		for (int k = 0; k < 3; k++)
		{
			let w = ArmaPorNome(pm, brutal ? ARMAS_BRUTAL[k] : ARMAS_VANILLA[k]);
			if (!w || w == travada) continue;
			if (w.Ammo1) w.Ammo1.Amount = max(w.Ammo1.Amount, w.Ammo1.MaxAmount);
			if (w.Ammo2) w.Ammo2.Amount = max(w.Ammo2.Amount, w.Ammo2.MaxAmount);
		}
	}

	void TickFuria(PlayerPawn pm)
	{
		if (pm.health < 100) pm.A_SetHealth(100);

		// garantia: as armas da fúria continuam no inventário (o Brutal Doom limpa o
		// inventário no começo da fase) e nunca fica de mãos vazias
		if (!ArmaPorNome(pm, NomeMaos()) || !ArmaPorNome(pm, NomeMinigun()) || !ArmaPorNome(pm, NomeFoguete()) || !ArmaPorNome(pm, NomeSSG()))
		{
			DarItem(pm, NomeMinigun());
			DarItem(pm, NomeFoguete());
			DarItem(pm, NomeSSG());
			DarItem(pm, NomeMaos());
		}
		if (!pm.FindInventory("PowerStrength")) pm.GiveInventory("PowerStrength", 1);
		if (!travada && !pm.FindInventory("PowerInfiniteAmmo")) DarMunicaoInfinita(pm);
		let rw = pm.player.ReadyWeapon;
		if ((!rw || rw is "MaosVazias") && !(pm.player.PendingWeapon is "Weapon"))
		{
			let maos = ArmaPorNome(pm, NomeMaos());
			if (maos) TrocarArmaNaHora(pm, maos);
		}

		if (agarrarTics > 0)
		{
			agarrarTics--;
			TentarAgarrar(pm);
		}

		VerificarGatilho(pm);
		EncherMunicao(pm);

		if (furiaTics > 0)
		{
			furiaTics--;
			raiva = 100. * furiaTics / FURIA_DURACAO;
			return;
		}
		// espera o gatilho soltar (até 30 s) e golpes/fatalities terminarem (até 4 s)
		if (travada && furiaExtra < 35 * 30) { furiaExtra++; return; }
		if (!(pm.player.WeaponState & WF_WEAPONREADY) && furiaExtra < 35 * 4) { furiaExtra++; return; }
		EncerrarFuria(pm);
	}

	// ----- agarrão automático (igual a apertar USAR com berserk no Brutal Doom) -----
	bool JaAgarrou(PlayerPawn pm)
	{
		for (Inventory i = pm.Inv; i; i = i.Inv)
		{
			String n = i.GetClassName();
			if (n.IndexOf("GrabbedA") == 0 || n ~== "HasImpFatality") return true;
		}
		return false;
	}

	Actor DemonioAgarravelMaisProximo(PlayerPawn pm, double raio)
	{
		class<Actor> imp = Actor.GetReplacement("DoomImp");
		Actor melhor = null;
		double dmin = raio;
		let it = BlockThingsIterator.Create(pm, raio);
		while (it.Next())
		{
			let m = it.thing;
			if (!m || !m.bIsMonster || m.health <= 0 || m.bFriendly) continue;
			if (!(m is imp) && !(m is "DoomImp")) continue;
			double d = pm.Distance2D(m);
			if (d < dmin && pm.CheckSight(m)) { dmin = d; melhor = m; }
		}
		return melhor;
	}

	void TentarAgarrar(PlayerPawn pm)
	{
		if (!brutal) { agarrarTics = 0; return; }
		if (JaAgarrou(pm)) { agarrarTics = 0; return; }
		let rw = pm.player.ReadyWeapon;
		if (!rw) return;
		String rn = rw.GetClassName();
		if (!(rn ~== "Melee_Attacks")) return;

		let alvo = DemonioAgarravelMaisProximo(pm, 420);
		if (!alvo) return;
		pm.A_Face(alvo, 0, 270);
		double d = pm.Distance2D(alvo);
		if (d > 110)
		{
			// avança em direção ao demônio
			pm.Vel.xy += pm.Vec2To(alvo).Unit() * 4;
		}
		else if (agarrarTics % 3 == 0)
		{
			DarItem(pm, "PressedUse");
		}
	}

	// ----- gatilho preso na minigun e no lança-foguetes -----
	int MunicaoTotal(Weapon w)
	{
		int t = 0;
		if (w.Ammo1) t += w.Ammo1.Amount;
		if (w.Ammo2 && w.Ammo2 != w.Ammo1) t += w.Ammo2.Amount;
		return t;
	}

	void VerificarGatilho(PlayerPawn pm)
	{
		let rw = pm.player.ReadyWeapon;
		bool apertou = (pm.player.cmd.buttons & BT_ATTACK) && !(pm.player.oldbuttons & BT_ATTACK);
		if (!travada && !jaTravou && rw && apertou)
		{
			String n = rw.GetClassName();
			if (n ~== NomeMinigun())
			{
				jaTravou = true;
				TravarGatilho(pm, rw, BALAS_TRAVADA);
			}
			else if (n ~== NomeFoguete())
			{
				jaTravou = true;
				TravarGatilho(pm, rw, FOGUETES_TRAVADA);
			}
		}
		if (travada) ManterGatilho(pm);
	}

	void TravarGatilho(PlayerPawn pm, Weapon w, int limite)
	{
		travada = w;
		travadaTics = 0;
		pm.TakeInventory("PowerInfiniteAmmo", 1);
		// limita a munição para a rajada ter fim
		// limita o estoque (o tipo de munição com maior capacidade; o outro é o pente)
		Inventory pool = w.Ammo1;
		if (w.Ammo2 && (!pool || w.Ammo2.MaxAmount > pool.MaxAmount)) pool = w.Ammo2;
		if (pool) pool.Amount = min(pool.Amount, limite);
		pm.A_Print("\cgO GATILHO TRAVOU!", 2);
	}

	void ManterGatilho(PlayerPawn pm)
	{
		let w = travada;
		travadaTics++;
		if (!w || w.Owner != pm || MunicaoTotal(w) <= 0 || travadaTics > 35 * 40)
		{
			SoltarGatilho(pm);
			return;
		}
		// trocar de arma solta o gatilho
		bool trocando = pm.player.PendingWeapon != WP_NOCHANGE && pm.player.PendingWeapon != null && pm.player.PendingWeapon != w;
		if (pm.player.ReadyWeapon != w || trocando)
		{
			SoltarGatilho(pm);
			return;
		}
		pm.player.cmd.buttons |= BT_ATTACK;
		if (pm.player.WeaponState & WF_WEAPONREADY) pm.FireWeapon(null);
	}

	void SoltarGatilho(PlayerPawn pm)
	{
		travada = null;
		DarMunicaoInfinita(pm);
		EncherMunicao(pm);
	}

	void EncerrarFuria(PlayerPawn pm)
	{
		emFuria = false;
		raiva = 0;
		carencia = 35 * 4;
		travada = null;
		agarrarTics = 0;
		pm.TakeInventory("PowerStrength", 1);
		pm.TakeInventory("PowerInfiniteAmmo", 1);
		if (brutal) LimparFichasBrutal(pm);
		ResetarArmas(pm);
		pm.Speed = pm.Default.Speed;
		pm.A_Print("A raiva passou...\nVoce nao quer machucar ninguem.", 3);
	}
}

// ---------------------------------------------------------------------
// Diretor: mantém os demônios insistindo e manda hordas.
// ---------------------------------------------------------------------
class FortalezaHandler : EventHandler
{
	const FIM_X = 7800.;

	bool ativo;
	Array<Actor> pontos;
	int proximaHorda;

	// música
	int  musicaAtual;
	int  musicaFim;
	bool tocandoFuria;
	bool precisaMusica;

	override void WorldLoaded(WorldEvent e)
	{
		ativo = (level.MapName ~== "FORTE01");
		if (!ativo) return;
		precisaMusica = true;
		if (e.IsSaveGame) return;
		musicaAtual = -1;
		pontos.Clear();
		let it = ThinkerIterator.Create("PontoDeHorda");
		Actor a;
		while (a = Actor(it.Next())) pontos.Push(a);
		proximaHorda = 35 * 6;
	}

	void PrepararJogador(int n)
	{
		if (!ativo || !playeringame[n]) return;
		let pm = players[n].mo;
		if (pm && !pm.FindInventory("FuriaControle")) pm.GiveInventory("FuriaControle", 1);
	}

	override void PlayerEntered(PlayerEvent e)   { PrepararJogador(e.PlayerNumber); }
	override void PlayerRespawned(PlayerEvent e) { PrepararJogador(e.PlayerNumber); }

	PlayerPawn JogadorPrincipal()
	{
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (playeringame[i] && players[i].mo && players[i].mo.health > 0) return players[i].mo;
		}
		return null;
	}

	override void WorldTick()
	{
		if (!ativo) return;
		for (int i = 0; i < MAXPLAYERS; i++) PrepararJogador(i);

		let p = JogadorPrincipal();
		if (!p) return;
		let fc = FuriaControle(p.FindInventory("FuriaControle"));
		bool furia = fc && fc.emFuria;
		double prog = clamp(p.pos.x / FIM_X, 0., 1.);

		AtualizarMusica(furia);

		if (level.time % 35 != 0) return;
		int vivosPerto = AticarDemonios(p);

		proximaHorda -= 35;
		if (proximaHorda > 0) return;
		proximaHorda = furia ? 35 * 2 : int(35 * (5 - 2.5 * prog));

		int limite = int(30 + 45 * prog) + (furia ? 25 : 0);
		if (vivosPerto < limite) MandarHorda(p, prog, furia);
	}

	// Atalho de teste: no console, "netevent furia_teste" enche a raiva na hora.
	override void NetworkProcess(ConsoleEvent e)
	{
		if (!ativo || !(e.Name ~== "furia_teste")) return;
		if (e.Player < 0 || !playeringame[e.Player] || !players[e.Player].mo) return;
		let fc = FuriaControle(players[e.Player].mo.FindInventory("FuriaControle"));
		if (fc && !fc.emFuria) fc.raiva = 100;
	}

	// ----- música: 3 faixas normais aleatórias; fúria toca D_FURIA do início, em loop -----
	void AtualizarMusica(bool furia)
	{
		if (furia && MusicaExiste("D_FURIA"))
		{
			if (!tocandoFuria || precisaMusica)
			{
				S_ChangeMusic("D_FURIA", 0, true, true);
				tocandoFuria = true;
				precisaMusica = false;
			}
			return;
		}
		if (tocandoFuria || precisaMusica || level.time >= musicaFim)
		{
			TocarMusicaNormal();
			tocandoFuria = false;
			precisaMusica = false;
		}
	}

	// As músicas vêm dos WADs/arquivos do próprio jogador; faixa ausente é pulada.
	static bool MusicaExiste(String nome)
	{
		return Wads.CheckNumForName(nome, Wads.ns_music) >= 0 || Wads.CheckNumForName(nome, Wads.ns_global) >= 0;
	}

	void TocarMusicaNormal()
	{
		int n = MusicasFortaleza.NOMES.Size();
		Array<int> disponiveis;
		for (int i = 0; i < n; i++)
			if (MusicaExiste(MusicasFortaleza.NOMES[i]) && (i != musicaAtual || n == 1)) disponiveis.Push(i);
		if (disponiveis.Size() == 0)
			for (int i = 0; i < n; i++)
				if (MusicaExiste(MusicasFortaleza.NOMES[i])) disponiveis.Push(i);
		if (disponiveis.Size() == 0) { musicaFim = level.time + 35 * 60; return; }
		int idx = disponiveis[random(0, disponiveis.Size() - 1)];
		musicaAtual = idx;
		musicaFim = level.time + MusicasFortaleza.TICS[idx];
		S_ChangeMusic(MusicasFortaleza.NOMES[idx], 0, false, true);
	}

	// Faz todo demônio num raio grande correr atrás do jogador. Retorna quantos há por perto.
	int AticarDemonios(PlayerPawn p)
	{
		int n = 0;
		let it = ThinkerIterator.Create("Actor");
		Actor m;
		while (m = Actor(it.Next()))
		{
			if (!m.bIsMonster || m.health <= 0 || m.bFriendly) continue;
			double d = m.Distance2D(p);
			if (d > 2400) continue;
			n++;
			if (m.target == null || m.target.health <= 0 || !(m.target is "PlayerPawn"))
			{
				m.target = p;
				m.LastHeard = p;
				if (m.SeeState && m.InStateSequence(m.CurState, m.SpawnState))
					m.SetState(m.SeeState);
			}
		}
		return n;
	}

	void MandarHorda(PlayerPawn p, double prog, bool furia)
	{
		if (pontos.Size() == 0) return;
		double dmin = furia ? 250. : 380.;
		double dmax = furia ? 1100. : 1500.;

		Array<int> frente, atras;
		for (int i = 0; i < pontos.Size(); i++)
		{
			let s = pontos[i];
			if (!s) continue;
			double d = s.Distance2D(p);
			if (d < dmin || d > dmax) continue;
			if (!furia && p.CheckSight(s) && random(0, 99) < 70) continue; // prefere surgir fora da vista
			if (s.pos.x >= p.pos.x - 64) frente.Push(i); else atras.Push(i);
		}
		if (frente.Size() + atras.Size() == 0) return;

		int grupos = furia ? 3 : 2;
		for (int g = 0; g < grupos; g++)
		{
			// 65% das vezes surge À FRENTE (bloqueia o caminho), senão atrás (fecha a retirada)
			Array<int> lista;
			if (frente.Size() > 0 && (atras.Size() == 0 || random(0, 99) < 65)) lista.Copy(frente);
			else lista.Copy(atras);
			if (lista.Size() == 0) continue;
			let s = pontos[lista[random(0, lista.Size() - 1)]];
			int qtd = random(2, 3 + int(3 * prog)) + (furia ? 2 : 0);
			for (int k = 0; k < qtd; k++) SurgirDemonio(p, s, prog);
		}
	}

	void SurgirDemonio(PlayerPawn p, Actor s, double prog)
	{
		vector2 xy = s.pos.xy + (frandom(-56, 56), frandom(-56, 56));
		Sector sec = level.PointInSector(xy);
		if (!sec) return;
		double z = sec.floorplane.ZatPoint(xy);

		int r = random(0, 99);
		class<Actor> tipo = "DoomImp";
		if (r >= 80 && r < 95) tipo = "Demon";
		else if (r >= 95) tipo = (prog > 0.6) ? (class<Actor>)("HellKnight") : (class<Actor>)("Spectre");

		let mo = Actor.Spawn(tipo, (xy, z), ALLOW_REPLACE);
		if (!mo) return;
		if (!mo.TestMobjLocation())
		{
			mo.ClearCounters();
			mo.Destroy();
			return;
		}
		Actor.Spawn("TeleportFog", mo.pos, ALLOW_REPLACE);
		mo.target = p;
		mo.LastHeard = p;
		if (mo.SeeState) mo.SetState(mo.SeeState);
	}

	// ----- HUD: barra de raiva -----
	override void RenderOverlay(RenderEvent e)
	{
		if (!ativo) return;
		let pm = players[consoleplayer].mo;
		if (!pm) return;
		let fc = FuriaControle(pm.FindInventory("FuriaControle"));
		if (!fc) return;

		int w = Screen.GetWidth();
		int h = Screen.GetHeight();
		if (fc.emFuria)
		{
			double pulso = 0.12 + 0.06 * sin(level.time * 12.);
			Screen.Dim(Color(255, 200, 0, 0), pulso, 0, 0, w, h);
		}

		int bw = w / 4;
		int bh = max(6, h / 70);
		int x = (w - bw) / 2;
		int y = h - h / 5;
		double frac = clamp(fc.raiva / 100., 0., 1.);
		Screen.Clear(x - 2, y - 2, x + bw + 2, y + bh + 2, Color(255, 0, 0, 0));
		Color c = fc.emFuria ? Color(255, 255, 60, 0) : Color(255, 170 + int(85 * frac), int(140 * (1 - frac)), 0);
		if (frac > 0) Screen.Clear(x, y, x + int(bw * frac), y + bh, c);

		String rotulo = fc.emFuria ? "F U R I A !" : "RAIVA";
		if (!fc.emFuria && fc.perto >= 3) rotulo = String.Format("RAIVA  -  cercado por %d", fc.perto);
		int tw = SmallFont.StringWidth(rotulo) * CleanXfac;
		Screen.DrawText(SmallFont, fc.emFuria ? Font.CR_YELLOW : Font.CR_RED,
			(w - tw) / 2, y - SmallFont.GetHeight() * CleanYfac - 4, rotulo, DTA_CleanNoMove, true);
	}
}
