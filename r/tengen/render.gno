package tengen

import (
	"chain/runtime"
	"sort"
	"strconv"
	"strings"

	"gno.land/p/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/goban"
	"gno.land/p/jeronimoalbi/mdform/v0"
	"gno.land/p/moul/md/v0"
	"gno.land/p/nt/markdown/sanitize/v0"
	"gno.land/p/nt/mux/v0"
	"gno.land/p/nt/seqid/v0"
)

func initRouter() {
	router = mux.NewRouter()
	router.HandleFunc("", renderHome)
	router.HandleFunc("game/{id}", renderGame)
	router.HandleFunc("sgf/{id}", renderSGF)
	router.HandleFunc("svg/{id}", renderSVGPage)
	router.HandleFunc("player/{addr}", renderPlayer)
	router.HandleFunc("ladder", renderLadder)
	router.SetNotFoundHandler(func(res *mux.ResponseWriter, req *mux.Request) {
		res.Write(md.H1("Not Found"))
		res.Write("Unknown path `" + sanitize.InlineText(req.Path) + "`. ")
		res.Write(md.Link("Back to Tengen Lobby", gRealmPath))
	})
}

func shortAddr(a address) string {
	s := a.String()
	if len(s) <= 14 {
		return s
	}
	return s[:8] + "..." + s[len(s)-4:]
}

func playerLink(a address) string {
	if a == "" {
		return "_Open_"
	}
	return md.Link(shortAddr(a), gRealmPath+":player/"+a.String())
}

func gameLink(id uint64, label string) string {
	return md.Link(label, gRealmPath+":game/"+strconv.FormatUint(id, 10))
}

func gnoButton(href, label, variant string) string {
	if variant == "" {
		return `<gno-button href="` + href + `" label="` + label + `" />`
	}
	return `<gno-button href="` + href + `" label="` + label + `" variant="` + variant + `" />`
}

func renderNav() string {
	return strings.Join([]string{
		md.Link("Lobby", gRealmPath),
		md.Link("Ladder", gRealmPath+":ladder"),
		md.Link("Daily Tsumego", gDailyPath),
	}, " · ") + "\n\n"
}

func renderHome(res *mux.ResponseWriter, _ *mux.Request) {
	res.Write(md.H1("Tengen — Go on Gno.land"))
	res.Write("> *Go, in Go, on Gno.* Every move is a transaction, the chain is the referee, and the board renders itself in gnoweb.\n\n")
	res.Write(renderNav())

	// Collect games by status (newest first).
	var openGames, activeGames, finishedGames []*Game
	games.ReverseIterate("", "", func(_ string, val any) bool {
		g := val.(*Game)
		switch g.Status {
		case StatusOpen:
			openGames = append(openGames, g)
		case StatusActive, StatusScoring:
			activeGames = append(activeGames, g)
		case StatusFinished:
			if g.Result != "Cancelled" {
				finishedGames = append(finishedGames, g)
			}
		}
		return false
	})

	res.Write("<gno-columns>\n")
	res.Write(md.H3("How to Play in 60 Seconds"))
	res.Write("- **1. Challenge:** Create a match below or click **Accept** on an open challenge.\n")
	res.Write("- **2. Play:** Click an intersection (9x9) or submit a coordinate like `D4` / `Q16`.\n")
	res.Write("- **3. Score:** Two consecutive passes enter dead-stone agreement; both confirm to compute Chinese area score on-chain.\n")
	res.Write("- **4. Guarantees:** Illegal moves (suicide, ko, positional superko) are rejected; finished games and ratings are immutable; stalled games can always be claimed via timeout.\n\n")
	res.Write("<gno-columns-sep>\n")
	res.Write(md.H3("Create a New Challenge"))
	form := mdform.New("exec", "CreateChallenge")
	form.Select("size", "9", "description", "Board size (9, 13, or 19)", "selected", "true")
	form.Select("size", "13")
	form.Select("size", "19")
	form.Input("komiTenths", "type", "number", "value", "75", "description", "Komi in tenths (75 = 7.5 komi)")
	form.Select("colorPref", "auto", "description", "Your color", "selected", "true")
	form.Select("colorPref", "black")
	form.Select("colorPref", "white")
	form.Input("opponent", "placeholder", "Optional g1... address (blank = open challenge)")
	form.Input("timeoutBlocks", "type", "number", "value", "1440", "description", "Timeout limit in blocks (1440 ~ 2h)")
	res.Write(form.String() + "\n")
	res.Write("</gno-columns>\n\n")

	res.Write(md.HorizontalRule())
	res.Write(md.H2("Open Challenges"))
	if len(openGames) == 0 {
		res.Write("_No open challenges right now. Create one above!_\n\n")
	} else {
		res.Write("| Game | Creator | Size | Komi | Color | Target | Action |\n")
		res.Write("|---|---|---|---|---|---|---|\n")
		for _, g := range openGames {
			idStr := strconv.FormatUint(uint64(g.ID), 10)
			acceptURL := RealmLink.Call("AcceptChallenge", "gameID", idStr)
			target := "Anyone"
			if g.Opponent != "" {
				target = playerLink(g.Opponent)
			}
			res.Write("| " + gameLink(uint64(g.ID), "#"+idStr) +
				" | " + playerLink(g.Creator) +
				" | " + strconv.Itoa(g.Size) + "x" + strconv.Itoa(g.Size) +
				" | " + goban.FormatTenths(g.KomiTenths) +
				" | " + sanitize.InlineText(g.ColorPref) +
				" | " + target +
				" | " + md.Link("Accept", acceptURL) + " |\n")
		}
		res.Write("\n")
	}

	res.Write(md.H2("Live Games"))
	if len(activeGames) == 0 {
		res.Write("_No active games at the moment._\n\n")
	} else {
		res.Write("| Game | Black | White | Size | Moves | Turn | Status |\n")
		res.Write("|---|---|---|---|---|---|---|\n")
		for _, g := range activeGames {
			idStr := strconv.FormatUint(uint64(g.ID), 10)
			res.Write("| " + gameLink(uint64(g.ID), "#"+idStr) +
				" | " + playerLink(g.Black) +
				" | " + playerLink(g.White) +
				" | " + strconv.Itoa(g.Size) + "x" + strconv.Itoa(g.Size) +
				" | " + strconv.Itoa(g.Board.MoveCount()) +
				" | " + g.Board.Turn.String() +
				" | " + g.Status.String() + " |\n")
		}
		res.Write("\n")
	}

	res.Write("<gno-columns>\n")
	res.Write(md.H2("Top Ladder"))
	res.Write(renderLeaderboardTable(10))
	res.Write("\n" + md.Link("Full Ladder →", gRealmPath+":ladder") + "\n")
	res.Write("<gno-columns-sep>\n")
	res.Write(md.H2("Recent Finished Games"))
	if len(finishedGames) == 0 {
		res.Write("_No finished games yet._\n")
	} else {
		res.Write("| Game | Black | White | Size | Result | SGF |\n")
		res.Write("|---|---|---|---|---|---|\n")
		limit := len(finishedGames)
		if limit > 10 {
			limit = 10
		}
		for i := 0; i < limit; i++ {
			g := finishedGames[i]
			idStr := strconv.FormatUint(uint64(g.ID), 10)
			res.Write("| " + gameLink(uint64(g.ID), "#"+idStr) +
				" | " + playerLink(g.Black) +
				" | " + playerLink(g.White) +
				" | " + strconv.Itoa(g.Size) + "x" + strconv.Itoa(g.Size) +
				" | " + sanitize.InlineText(g.Result) +
				" | " + md.Link("SGF", gRealmPath+":sgf/"+idStr) + " |\n")
		}
	}
	res.Write("</gno-columns>\n")
}

func renderGame(res *mux.ResponseWriter, req *mux.Request) {
	idStr := req.GetVar("id")
	id, err := strconv.ParseUint(idStr, 10, 64)
	if err != nil {
		res.Write(md.H1("Invalid Game ID"))
		res.Write(md.Link("Back to Lobby", gRealmPath))
		return
	}
	g, ok := getGame(id)
	if !ok {
		res.Write(md.H1("Game Not Found"))
		res.Write("Game #" + sanitize.InlineText(idStr) + " does not exist. " + md.Link("Back to Lobby", gRealmPath))
		return
	}

	res.Write(md.H1("Game #" + idStr + " (" + strconv.Itoa(g.Size) + "x" + strconv.Itoa(g.Size) + ") — " + g.Status.String()))
	res.Write(renderNav())

	// Player & clock summary.
	nowH := runtime.ChainHeight()
	elapsed := nowH - g.LastMoveBlock
	remaining := g.TimeoutBlocks - elapsed
	clockText := strconv.FormatInt(remaining, 10) + " blocks left"
	if remaining < 0 {
		clockText = "**TIMEOUT EXPIRED** (overdue by " + strconv.FormatInt(-remaining, 10) + " blocks)"
	}

	res.Write("| Seat | Player | Captures | Komi |\n")
	res.Write("|---|---|---|---|\n")
	res.Write("| **Black** | " + playerLink(g.Black) + " | " + strconv.Itoa(g.Board.BlackCaptures) + " | — |\n")
	res.Write("| **White** | " + playerLink(g.White) + " | " + strconv.Itoa(g.Board.WhiteCaptures) + " | " + goban.FormatTenths(g.KomiTenths) + " |\n\n")

	if g.Status == StatusActive {
		res.Write("**Turn:** " + g.Board.Turn.String() + " · **Moves:** " + strconv.Itoa(g.Board.MoveCount()) + " · **Clock:** " + clockText)
		if g.Board.KoPoint.IsValid(g.Size) {
			res.Write(" · **Ko:** `" + goban.FormatCoord(g.Board.KoPoint, g.Size) + "`")
		}
		res.Write("\n\n")
	} else if g.Status == StatusScoring {
		res.Write("**Phase:** Dead-Stone Agreement · **Black agreed:** " + strconv.FormatBool(g.DeadAgreedBlack) + " · **White agreed:** " + strconv.FormatBool(g.DeadAgreedWhite) + " · **Clock:** " + clockText + "\n\n")
	} else if g.Status == StatusFinished {
		res.Write("**Final Result:** **" + sanitize.InlineText(g.Result) + "**")
		if g.Winner != "" {
			res.Write(" · **Winner:** " + playerLink(g.Winner))
		}
		res.Write("\n\n")
	}

	// Render board SVG.
	svgOpts := goban.SVGOptions{
		ShowCoords: true,
		Dead:       g.DeadStones,
	}
	var previewScore *goban.ScoreResult
	if g.Status == StatusScoring {
		if sc, scErr := goban.ScoreChinese(g.Board, g.DeadStones, g.KomiTenths); scErr == nil {
			previewScore = sc
			svgOpts.Territory = sc.TerritoryMap
		}
	} else if g.Score != nil {
		previewScore = g.Score
		svgOpts.Territory = g.Score.TerritoryMap
	}

	res.Write("<gno-columns>\n")
	res.Write(goban.RenderSVGMarkdown(g.Board, "Game #"+idStr, svgOpts) + "\n\n")
	res.Write("<gno-columns-sep>\n")

	// Action panel.
	switch g.Status {
	case StatusOpen:
		res.Write(md.H3("Challenge Actions"))
		res.Write(gnoButton(RealmLink.Call("AcceptChallenge", "gameID", idStr), "Accept Challenge", "success") + "\n\n")
		res.Write(gnoButton(RealmLink.Call("CancelChallenge", "gameID", idStr), "Cancel Challenge", "outline") + "\n\n")

	case StatusActive:
		res.Write(md.H3("Play a Move"))
		moveForm := mdform.New("exec", "PlayMove")
		moveForm.Input("gameID", "value", idStr, "readonly", "true")
		moveForm.Input("coord", "placeholder", "e.g. D4, Q16, or PASS", "required", "true")
		res.Write(moveForm.String() + "\n\n")
		res.Write(gnoButton(RealmLink.Call("Pass", "gameID", idStr), "Pass Turn", "note") + " ")
		res.Write(gnoButton(RealmLink.Call("Resign", "gameID", idStr), "Resign", "caution outline") + " ")
		if remaining < 0 {
			res.Write(gnoButton(RealmLink.Call("ClaimTimeout", "gameID", idStr), "Claim Timeout", "warning"))
		}
		res.Write("\n\n")

	case StatusScoring:
		res.Write(md.H3("Dead-Stone Agreement"))
		if previewScore != nil {
			res.Write("**Projected Chinese Score:** **" + previewScore.Summary() + "**  \n")
			res.Write("Black: " + strconv.Itoa(previewScore.BlackStones) + " stones + " + strconv.Itoa(previewScore.BlackTerritory) + " territory = " + strconv.Itoa(previewScore.BlackArea) + "  \n")
			res.Write("White: " + strconv.Itoa(previewScore.WhiteStones) + " stones + " + strconv.Itoa(previewScore.WhiteTerritory) + " territory + " + goban.FormatTenths(previewScore.KomiTenths) + " komi\n\n")
		}
		deadForm := mdform.New("exec", "MarkDeadGroup")
		deadForm.Input("gameID", "value", idStr, "readonly", "true")
		deadForm.Input("coord", "placeholder", "Stone coord in dead group (e.g. C3)", "required", "true")
		res.Write(deadForm.String() + "\n\n")
		res.Write(gnoButton(RealmLink.Call("ConfirmDeadStones", "gameID", idStr), "Confirm Dead Stones", "success") + " ")
		res.Write(gnoButton(RealmLink.Call("DisputeDeadStones", "gameID", idStr), "Dispute & Resume", "warning outline") + " ")
		res.Write(gnoButton(RealmLink.Call("Resign", "gameID", idStr), "Resign", "caution outline") + "\n\n")

	case StatusFinished:
		res.Write(md.H3("Result Breakdown"))
		if previewScore != nil {
			res.Write("- **Score:** " + previewScore.Summary() + "\n")
			res.Write("- **Black Area:** " + strconv.Itoa(previewScore.BlackArea) + " (" + strconv.Itoa(previewScore.BlackStones) + " stones + " + strconv.Itoa(previewScore.BlackTerritory) + " territory)\n")
			res.Write("- **White Area:** " + strconv.Itoa(previewScore.WhiteArea) + " (" + strconv.Itoa(previewScore.WhiteStones) + " stones + " + strconv.Itoa(previewScore.WhiteTerritory) + " territory) + " + goban.FormatTenths(previewScore.KomiTenths) + " komi\n")
			res.Write("- **Neutral (Dame):** " + strconv.Itoa(previewScore.Neutral) + "\n\n")
		} else {
			res.Write("- **Outcome:** " + sanitize.InlineText(g.Result) + "\n\n")
		}
	}

	res.Write("**Share & Export:** " +
		md.Link("Download SGF", gRealmPath+":sgf/"+idStr) + " · " +
		md.Link("Position Card (SVG)", gRealmPath+":svg/"+idStr) + " · " +
		md.Link("Permalink", gRealmPath+":game/"+idStr) + "\n")
	res.Write("</gno-columns>\n\n")

	// One-click clickable board grid for 9x9 active games.
	if g.Status == StatusActive && g.Size == 9 {
		res.Write(md.H3("One-Click Move Grid (9x9)"))
		res.Write(renderClickableGrid9x9(g, idStr) + "\n")
	}

	// Move list.
	res.Write(md.H3("Move History (" + strconv.Itoa(g.Board.MoveCount()) + " moves)"))
	if len(g.Board.Moves) == 0 {
		res.Write("_No moves played yet._\n")
	} else {
		var sb strings.Builder
		for i, mv := range g.Board.Moves {
			if i > 0 {
				sb.WriteString(" · ")
			}
			sb.WriteString(strconv.Itoa(i + 1))
			sb.WriteString(". ")
			sb.WriteString(mv.Color.Char())
			sb.WriteByte(' ')
			if mv.Pass {
				sb.WriteString("PASS")
			} else {
				sb.WriteString(goban.FormatCoord(mv.Point, g.Size))
			}
		}
		res.Write(sb.String() + "\n")
	}
}

func renderClickableGrid9x9(g *Game, idStr string) string {
	var sb strings.Builder
	sb.WriteString("| |")
	for x := 0; x < 9; x++ {
		sb.WriteByte(' ')
		sb.WriteByte(goban.ColLetters[x])
		sb.WriteString(" |")
	}
	sb.WriteString("\n|---|")
	for x := 0; x < 9; x++ {
		sb.WriteString("---|")
	}
	sb.WriteByte('\n')

	for y := 0; y < 9; y++ {
		row := strconv.Itoa(9 - y)
		sb.WriteString("| **")
		sb.WriteString(row)
		sb.WriteString("** |")
		for x := 0; x < 9; x++ {
			st := g.Board.At(x, y)
			switch st {
			case goban.Black:
				sb.WriteString(" ● |")
			case goban.White:
				sb.WriteString(" ○ |")
			default:
				coord := goban.FormatCoord(goban.Point{X: x, Y: y}, 9)
				url := RealmLink.Call("PlayMove", "gameID", idStr, "coord", coord)
				sb.WriteString(" [" + coord + "](" + url + ") |")
			}
		}
		sb.WriteByte('\n')
	}
	return sb.String()
}

func renderSGF(res *mux.ResponseWriter, req *mux.Request) {
	idStr := req.GetVar("id")
	id, err := strconv.ParseUint(idStr, 10, 64)
	if err != nil {
		res.Write(md.H1("Invalid Game ID"))
		return
	}
	g, ok := getGame(id)
	if !ok {
		res.Write(md.H1("Game Not Found"))
		return
	}
	sgf := GetGameSGF(uint64(g.ID))
	res.Write(md.H1("Game #" + idStr + " — SGF Record"))
	res.Write(renderNav())
	res.Write(md.Link("← Back to Game #"+idStr, gRealmPath+":game/"+idStr) + "\n\n")
	res.Write("Save the text below as `tengen-game-" + idStr + ".sgf` to open in Sabaki, Lizzie, or any Go client:\n\n")
	res.Write(md.LanguageCodeBlock("sgf", sgf) + "\n")
}

func renderSVGPage(res *mux.ResponseWriter, req *mux.Request) {
	idStr := req.GetVar("id")
	id, err := strconv.ParseUint(idStr, 10, 64)
	if err != nil {
		res.Write(md.H1("Invalid Game ID"))
		return
	}
	g, ok := getGame(id)
	if !ok {
		res.Write(md.H1("Game Not Found"))
		return
	}
	opts := goban.SVGOptions{
		ShowCoords: true,
		Dead:       g.DeadStones,
	}
	if g.Score != nil {
		opts.Territory = g.Score.TerritoryMap
	}
	res.Write(md.H1("Game #" + idStr + " — Position Snapshot"))
	res.Write(renderNav())
	res.Write(goban.RenderSVGMarkdown(g.Board, "Tengen Game #"+idStr, opts) + "\n\n")
	res.Write(md.Link("Open Interactive Match →", gRealmPath+":game/"+idStr) + " · " + md.Link("SGF", gRealmPath+":sgf/"+idStr) + "\n")
}

func renderPlayer(res *mux.ResponseWriter, req *mux.Request) {
	rawAddr := req.GetVar("addr")
	addr := address(rawAddr)
	if !addr.IsValid() {
		res.Write(md.H1("Invalid Player Address"))
		res.Write(md.Link("Back to Lobby", gRealmPath))
		return
	}

	pv := GetPlayer(addr)
	res.Write(md.H1("Player " + shortAddr(addr)))
	res.Write(renderNav())
	res.Write("**Address:** `" + addr.String() + "`  \n")
	res.Write("**Elo Rating:** " + strconv.Itoa(pv.Rating) + " · **Record:** " +
		strconv.Itoa(pv.Wins) + "W – " + strconv.Itoa(pv.Losses) + "L – " + strconv.Itoa(pv.Draws) + "D (" +
		strconv.Itoa(pv.GamesPlayed) + " games)\n\n")

	challengeURL := RealmLink.Call("CreateChallenge", "size", "9", "komiTenths", "75", "colorPref", "auto", "opponent", addr.String(), "timeoutBlocks", "1440")
	res.Write(gnoButton(challengeURL, "Challenge This Player (9x9)", "note") + "\n\n")

	res.Write(md.H2("Match History"))
	val := players.Get(addr.String())
	if val == nil || len(val.(*Player).GameIDs) == 0 {
		res.Write("_No completed or active games yet._\n")
		return
	}

	p := val.(*Player)
	res.Write("| Game | Black | White | Size | Status | Result |\n")
	res.Write("|---|---|---|---|---|---|\n")
	for i := len(p.GameIDs) - 1; i >= 0; i-- {
		gid := p.GameIDs[i]
		g, ok := getGame(gid)
		if !ok {
			continue
		}
		idStr := strconv.FormatUint(gid, 10)
		res.Write("| " + gameLink(gid, "#"+idStr) +
			" | " + playerLink(g.Black) +
			" | " + playerLink(g.White) +
			" | " + strconv.Itoa(g.Size) + "x" + strconv.Itoa(g.Size) +
			" | " + g.Status.String() +
			" | " + sanitize.InlineText(g.Result) + " |\n")
	}
	_ = seqid.ID(0)
}

func renderLadder(res *mux.ResponseWriter, _ *mux.Request) {
	res.Write(md.H1("Tengen Elo Ladder"))
	res.Write(renderNav())
	res.Write(renderLeaderboardTable(100))
}

type playerByRating []*Player

func (a playerByRating) Len() int { return len(a) }
func (a playerByRating) Swap(i, j int) {
	a[i], a[j] = a[j], a[i]
}
func (a playerByRating) Less(i, j int) bool {
	if a[i].Rating != a[j].Rating {
		return a[i].Rating > a[j].Rating
	}
	if a[i].Wins != a[j].Wins {
		return a[i].Wins > a[j].Wins
	}
	return a[i].Addr.String() < a[j].Addr.String()
}

func renderLeaderboardTable(limit int) string {
	if players.Size() == 0 {
		return "_No rated players yet._\n"
	}
	list := make([]*Player, 0, players.Size())
	players.Iterate("", "", func(_ string, val any) bool {
		list = append(list, val.(*Player))
		return false
	})
	sort.Sort(playerByRating(list))
	if limit > 0 && len(list) > limit {
		list = list[:limit]
	}

	var sb strings.Builder
	sb.WriteString("| Rank | Player | Rating | W-L-D | Games |\n")
	sb.WriteString("|---|---|---|---|---|\n")
	for idx, p := range list {
		sb.WriteString("| #")
		sb.WriteString(strconv.Itoa(idx + 1))
		sb.WriteString(" | ")
		sb.WriteString(playerLink(p.Addr))
		sb.WriteString(" | **")
		sb.WriteString(strconv.Itoa(p.Rating))
		sb.WriteString("** | ")
		sb.WriteString(strconv.Itoa(p.Wins))
		sb.WriteByte('-')
		sb.WriteString(strconv.Itoa(p.Losses))
		sb.WriteByte('-')
		sb.WriteString(strconv.Itoa(p.Draws))
		sb.WriteString(" | ")
		sb.WriteString(strconv.Itoa(len(p.GameIDs)))
		sb.WriteString(" |\n")
	}
	return sb.String()
}
