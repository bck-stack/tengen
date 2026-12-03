package cup

import (
	"strconv"
	"strings"
	"testing"

	"gno.land/p/nt/avl/v0"
	"gno.land/p/nt/testutils/v0"
	"gno.land/p/nt/uassert/v0"
	"gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen"
)

func testPlayers() (address, address, address, address) {
	return testutils.TestAddress("p1"),
		testutils.TestAddress("p2"),
		testutils.TestAddress("p3"),
		testutils.TestAddress("p4")
}

func resetCups() {
	nextCupID = 0
	cups = avl.NewTree()
}

// playTengenResign creates a correspondence match in r/tengen and finishes it cleanly
// by having loser resign.
func playTengenResign(cur realm, black, white address, size, komiTenths int, blackWins bool) uint64 {
	testing.SetRealm(testing.NewUserRealm(black))
	gid := tengen.CreateCorrespondenceChallenge(cross(cur), size, komiTenths, "black", white.String(), 3)
	testing.SetRealm(testing.NewUserRealm(white))
	tengen.AcceptChallenge(cross(cur), gid)

	if blackWins {
		testing.SetRealm(testing.NewUserRealm(white))
		tengen.Resign(cross(cur), gid)
	} else {
		testing.SetRealm(testing.NewUserRealm(black))
		tengen.Resign(cross(cur), gid)
	}
	return gid
}

// playTengenDraw finishes a zero-komi game as Jigo via two passes and dead-stone confirmation.
func playTengenDraw(cur realm, black, white address, size int) uint64 {
	testing.SetRealm(testing.NewUserRealm(black))
	gid := tengen.CreateCorrespondenceChallenge(cross(cur), size, 0, "black", white.String(), 3)
	testing.SetRealm(testing.NewUserRealm(white))
	tengen.AcceptChallenge(cross(cur), gid)
	testing.SetRealm(testing.NewUserRealm(black))
	tengen.Pass(cross(cur), gid)
	testing.SetRealm(testing.NewUserRealm(white))
	tengen.Pass(cross(cur), gid)
	testing.SetRealm(testing.NewUserRealm(black))
	tengen.ConfirmDeadStones(cross(cur), gid)
	testing.SetRealm(testing.NewUserRealm(white))
	tengen.ConfirmDeadStones(cross(cur), gid)
	return gid
}

func TestRoundRobinFullTournamentThreePlayersWithByes(cur realm, t *testing.T) {
	resetCups()
	p1, p2, p3, _ := testPlayers()

	testing.SetRealm(testing.NewUserRealm(p1))
	cid := CreateCup(cross(cur), "Autumn 9x9 Round Robin", "round-robin", 9, 75, 4, 3)
	uassert.Equal(t, uint64(1), cid)
	uassert.Equal(t, uint64(1), CupCount())

	testing.SetRealm(testing.NewUserRealm(p2))
	JoinCup(cross(cur), cid)
	testing.SetRealm(testing.NewUserRealm(p3))
	JoinCup(cross(cur), cid)

	// Start with 3 players -> odd count generates 3 rounds with 1 bye each.
	testing.SetRealm(testing.NewUserRealm(p1))
	StartCup(cross(cur), cid)

	cv := GetCup(cid)
	uassert.Equal(t, StatusInProgress, cv.Status)
	uassert.Equal(t, 3, cv.TotalRounds)
	uassert.Equal(t, 1, cv.CurrentRound)

	cupObj := mustGetCup(cid)
	for r := 1; r <= 3; r++ {
		for _, m := range cupObj.Rounds[r-1] {
			if m.IsBye {
				continue
			}
			// Make p1 always win when p1 plays; otherwise p2 beats p3.
			blackWins := m.Black == p1 || (m.Black == p2 && m.White == p3)
			gid := playTengenResign(cur, m.Black, m.White, 9, 75, blackWins)

			testing.SetRealm(testing.NewUserRealm(m.Black))
			LinkMatch(cross(cur), cid, r, m.Index, gid)
			RecordMatchResult(cross(cur), cid, r, m.Index)
		}
	}

	cv = GetCup(cid)
	uassert.Equal(t, StatusCompleted, cv.Status)
	uassert.Equal(t, p1.String(), cv.Champion.String())
	uassert.Equal(t, 6, cupObj.Standings[p1.String()].PointsX2) // 2 wins + 1 bye = 3.0 pts (6 x2)
	uassert.Equal(t, 4, cupObj.Standings[p2.String()].PointsX2) // 1 win + 1 bye = 2.0 pts
	uassert.Equal(t, 2, cupObj.Standings[p3.String()].PointsX2) // 0 wins + 1 bye = 1.0 pt
}

func TestSwissTournamentFourPlayersAutoPairingsAndSOS(cur realm, t *testing.T) {
	resetCups()
	p1, p2, p3, p4 := testPlayers()

	testing.SetRealm(testing.NewUserRealm(p1))
	cid := CreateCup(cross(cur), "Winter Swiss Open", "swiss", 9, 75, 4, 7)

	testing.SetRealm(testing.NewUserRealm(p2))
	JoinCup(cross(cur), cid)
	testing.SetRealm(testing.NewUserRealm(p3))
	JoinCup(cross(cur), cid)
	// Non-creator cannot start before maxPlayers reached.
	uassert.AbortsWithMessage(t, cur, "cup: only creator can start before tournament is full", func() {
		StartCup(cross(cur), cid)
	})
	testing.SetRealm(testing.NewUserRealm(p4))
	JoinCup(cross(cur), cid)

	// Anyone can start once maxPlayers (4) joined.
	StartCup(cross(cur), cid)
	cv := GetCup(cid)
	uassert.Equal(t, 3, cv.TotalRounds)
	uassert.Equal(t, 1, cv.CurrentRound)

	cupObj := mustGetCup(cid)
	// Round 1: p1 and p2 win their pairings.
	for _, m := range cupObj.Rounds[0] {
		blackWins := m.Black == p1 || m.Black == p2
		gid := playTengenResign(cur, m.Black, m.White, 9, 75, blackWins)
		testing.SetRealm(testing.NewUserRealm(p1))
		LinkMatch(cross(cur), cid, 1, m.Index, gid)
		RecordMatchResult(cross(cur), cid, 1, m.Index)
	}
	uassert.Equal(t, 2, GetCup(cid).CurrentRound)
	uassert.Equal(t, 2, len(cupObj.Rounds))

	// Round 2: p1 beats opponent, p3 beats p4.
	for _, m := range cupObj.Rounds[1] {
		var blackWins bool
		if m.Black == p1 || m.White == p1 {
			blackWins = m.Black == p1
		} else {
			blackWins = m.Black == p3
		}
		gid := playTengenResign(cur, m.Black, m.White, 9, 75, blackWins)
		testing.SetRealm(testing.NewUserRealm(p1))
		LinkMatch(cross(cur), cid, 2, m.Index, gid)
		RecordMatchResult(cross(cur), cid, 2, m.Index)
	}
	uassert.Equal(t, 3, GetCup(cid).CurrentRound)

	// Round 3: p1 beats remaining opponent -> 3.0 pts undefeated champion.
	for _, m := range cupObj.Rounds[2] {
		var blackWins bool
		if m.Black == p1 || m.White == p1 {
			blackWins = m.Black == p1
		} else {
			blackWins = m.Black == p2
		}
		gid := playTengenResign(cur, m.Black, m.White, 9, 75, blackWins)
		testing.SetRealm(testing.NewUserRealm(p1))
		LinkMatch(cross(cur), cid, 3, m.Index, gid)
		RecordMatchResult(cross(cur), cid, 3, m.Index)
	}

	cv = GetCup(cid)
	uassert.Equal(t, StatusCompleted, cv.Status)
	uassert.Equal(t, p1.String(), cv.Champion.String())
	uassert.Equal(t, 6, cupObj.Standings[p1.String()].PointsX2)
}

func TestCupDrawResultAndValidationGuards(cur realm, t *testing.T) {
	resetCups()
	p1, p2, p3, p4 := testPlayers()

	testing.SetRealm(testing.NewUserRealm(p1))
	uassert.AbortsWithMessage(t, cur, "cup: format must be round-robin or swiss", func() {
		CreateCup(cross(cur), "Bad Cup", "knockout", 9, 0, 4, 3)
	})
	uassert.AbortsWithMessage(t, cur, "cup: board size must be 9, 13, or 19", func() {
		CreateCup(cross(cur), "Bad Size", "swiss", 11, 0, 4, 3)
	})

	cid := CreateCup(cross(cur), "Zero Komi League", "round-robin", 9, 0, 3, 2)
	testing.SetRealm(testing.NewUserRealm(p2))
	JoinCup(cross(cur), cid)
	uassert.AbortsWithMessage(t, cur, "cup: player already registered", func() {
		JoinCup(cross(cur), cid)
	})
	testing.SetRealm(testing.NewUserRealm(p3))
	JoinCup(cross(cur), cid)
	testing.SetRealm(testing.NewUserRealm(p4))
	uassert.AbortsWithMessage(t, cur, "cup: tournament is full", func() {
		JoinCup(cross(cur), cid)
	})

	testing.SetRealm(testing.NewUserRealm(p1))
	StartCup(cross(cur), cid)
	cupObj := mustGetCup(cid)
	// Pick the non-bye match in Round 1 and play a draw on tengen.
	for _, m := range cupObj.Rounds[0] {
		if m.IsBye {
			continue
		}
		// Linking wrong board size must abort.
		badGame := playTengenResign(cur, m.Black, m.White, 13, 0, true)
		testing.SetRealm(testing.NewUserRealm(p1))
		uassert.AbortsWithMessage(t, cur, "cup: game board size does not match tournament", func() {
			LinkMatch(cross(cur), cid, 1, m.Index, badGame)
		})

		drawGame := playTengenDraw(cur, m.Black, m.White, 9)
		testing.SetRealm(testing.NewUserRealm(p1))
		LinkMatch(cross(cur), cid, 1, m.Index, drawGame)
		RecordMatchResult(cross(cur), cid, 1, m.Index)
		uassert.Equal(t, 1, cupObj.Standings[m.Black.String()].Draws)
		uassert.Equal(t, 1, cupObj.Standings[m.White.String()].Draws)
	}
}

func TestCupRenderRoutes(cur realm, t *testing.T) {
	resetCups()
	p1, p2, p3, _ := testPlayers()
	testing.SetRealm(testing.NewUserRealm(p1))
	cid := CreateCup(cross(cur), "Tengen Showcase Cup", "round-robin", 9, 75, 4, 3)

	listOut := Render("")
	uassert.True(t, strings.Contains(listOut, "Tengen Cup — On-Chain Go Tournaments"))
	uassert.True(t, strings.Contains(listOut, "Tengen Showcase Cup"))
	uassert.True(t, strings.Contains(listOut, `exec="CreateCup"`))

	testing.SetRealm(testing.NewUserRealm(p2))
	JoinCup(cross(cur), cid)
	testing.SetRealm(testing.NewUserRealm(p3))
	JoinCup(cross(cur), cid)
	testing.SetRealm(testing.NewUserRealm(p1))
	StartCup(cross(cur), cid)

	detail := Render("cup/" + strconv.FormatUint(cid, 10))
	uassert.True(t, strings.Contains(detail, "Tengen Showcase Cup"))
	uassert.True(t, strings.Contains(detail, "Standings (3/4 players)"))
	uassert.True(t, strings.Contains(detail, "Round 1"))
	uassert.True(t, strings.Contains(detail, "CreateCorrespondenceChallenge"))

	nf := Render("cup/999")
	uassert.True(t, strings.Contains(nf, "Tournament Not Found"))
}
