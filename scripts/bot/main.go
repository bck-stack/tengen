// Command bot queries a Tengen Go match via Gno RPC (vm/qeval) and plays
// a legal tactical move via gnokey when it is the bot's turn.
package main

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"regexp"
	"strconv"
	"strings"
)

const cols = "ABCDEFGHJKLMNOPQRST"

type rpcRequest struct {
	JSONRPC string      `json:"jsonrpc"`
	ID      int         `json:"id"`
	Method  string      `json:"method"`
	Params  interface{} `json:"params"`
}

type abciParams struct {
	Path   string `json:"path"`
	Data   string `json:"data"`
	Height string `json:"height"`
	Prove  bool   `json:"prove"`
}

type abciResponse struct {
	Result struct {
		Response struct {
			ResponseBase struct {
				Data  string          `json:"Data"`
				Error json.RawMessage `json:"Error"`
			} `json:"ResponseBase"`
		} `json:"response"`
	} `json:"result"`
	Error *struct {
		Message string `json:"message"`
	} `json:"error"`
}

func abciQuery(rpcURL, path, payload string) (string, error) {
	reqBody, err := json.Marshal(rpcRequest{
		JSONRPC: "2.0",
		ID:      1,
		Method:  "abci_query",
		Params: abciParams{
			Path:   path,
			Data:   base64.StdEncoding.EncodeToString([]byte(payload)),
			Height: "0",
			Prove:  false,
		},
	})
	if err != nil {
		return "", err
	}

	resp, err := http.Post(strings.TrimRight(rpcURL, "/"), "application/json", bytes.NewReader(reqBody))
	if err != nil {
		return "", err
	}
	defer resp.Body.Close()

	raw, err := io.ReadAll(resp.Body)
	if err != nil {
		return "", err
	}
	var parsed abciResponse
	if err := json.Unmarshal(raw, &parsed); err != nil {
		return "", err
	}
	if parsed.Error != nil {
		return "", fmt.Errorf("rpc error: %s", parsed.Error.Message)
	}
	errBytes := bytes.TrimSpace(parsed.Result.Response.ResponseBase.Error)
	if len(errBytes) > 0 && string(errBytes) != "null" {
		return "", fmt.Errorf("abci error: %s", string(errBytes))
	}
	decoded, err := base64.StdEncoding.DecodeString(parsed.Result.Response.ResponseBase.Data)
	if err != nil {
		return "", err
	}
	return string(decoded), nil
}

func unquoteGnoEvalString(raw string) string {
	trimmed := strings.TrimSpace(raw)
	const suffix = " string)"
	if strings.HasPrefix(trimmed, `("`) && strings.HasSuffix(trimmed, suffix) {
		inner := trimmed[1 : len(trimmed)-len(suffix)]
		if s, err := strconv.Unquote(inner); err == nil {
			return s
		}
	}
	return trimmed
}

type simpleBoard struct {
	size   int
	stones []int // 0 empty, 1 black, 2 white
	turn   int
	last   [2]int // last opponent move x, y or -1
}

func boardFromSGF(sgf string, size int) *simpleBoard {
	b := &simpleBoard{
		size:   size,
		stones: make([]int, size*size),
		turn:   1,
		last:   [2]int{-1, -1},
	}
	re := regexp.MustCompile(`;([BW])\[([a-t]{0,2})\]`)
	matches := re.FindAllStringSubmatch(sgf, -1)
	for _, m := range matches {
		color := 1
		if m[1] == "W" {
			color = 2
		}
		coord := m[2]
		if len(coord) == 2 && !(size <= 19 && coord == "tt") {
			x := int(coord[0] - 'a')
			y := int(coord[1] - 'a')
			if x >= 0 && x < size && y >= 0 && y < size {
				b.stones[y*size+x] = color
				b.last = [2]int{x, y}
				// Clear adjacent enemy groups with 0 liberties (approximate replay check).
				opp := 3 - color
				for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
					nx, ny := x+d[0], y+d[1]
					if nx >= 0 && nx < size && ny >= 0 && ny < size && b.stones[ny*size+nx] == opp {
						grp, libs := b.group(nx, ny)
						if libs == 0 {
							for _, idx := range grp {
								b.stones[idx] = 0
							}
						}
					}
				}
			}
		}
		b.turn = 3 - color
	}
	return b
}

func (b *simpleBoard) group(sx, sy int) ([]int, int) {
	color := b.stones[sy*b.size+sx]
	visited := make([]bool, b.size*b.size)
	libSeen := make([]bool, b.size*b.size)
	queue := []int{sy*b.size + sx}
	visited[sy*b.size+sx] = true
	var grp []int
	libs := 0
	for len(queue) > 0 {
		idx := queue[0]
		queue = queue[1:]
		grp = append(grp, idx)
		x, y := idx%b.size, idx/b.size
		for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
			nx, ny := x+d[0], y+d[1]
			if nx < 0 || nx >= b.size || ny < 0 || ny >= b.size {
				continue
			}
			nidx := ny*b.size + nx
			if b.stones[nidx] == 0 {
				if !libSeen[nidx] {
					libSeen[nidx] = true
					libs++
				}
			} else if b.stones[nidx] == color && !visited[nidx] {
				visited[nidx] = true
				queue = append(queue, nidx)
			}
		}
	}
	return grp, libs
}

func (b *simpleBoard) pickMove() string {
	bestCoord := "PASS"
	bestScore := -1000
	center := b.size / 2

	stars := [][2]int{{center, center}}
	if b.size == 9 {
		stars = append(stars, [2]int{2, 2}, [2]int{6, 2}, [2]int{2, 6}, [2]int{6, 6})
	} else if b.size == 13 {
		stars = append(stars, [2]int{3, 3}, [2]int{9, 3}, [2]int{3, 9}, [2]int{9, 9})
	} else {
		stars = append(stars, [2]int{3, 3}, [2]int{15, 3}, [2]int{3, 15}, [2]int{15, 15}, [2]int{9, 3}, [2]int{9, 15})
	}

	starSet := make(map[int]bool)
	for _, s := range stars {
		starSet[s[1]*b.size+s[0]] = true
	}

	opp := 3 - b.turn
	for y := 0; y < b.size; y++ {
		for x := 0; x < b.size; x++ {
			idx := y*b.size + x
			if b.stones[idx] != 0 {
				continue
			}
			// Simulate placement locally to avoid suicide and prefer captures / atari / stars.
			b.stones[idx] = b.turn
			captured := 0
			for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
				nx, ny := x+d[0], y+d[1]
				if nx >= 0 && nx < b.size && ny >= 0 && ny < b.size && b.stones[ny*b.size+nx] == opp {
					grp, libs := b.group(nx, ny)
					if libs == 0 {
						captured += len(grp)
					}
				}
			}
			_, myLibs := b.group(x, y)
			b.stones[idx] = 0

			if captured == 0 && myLibs == 0 {
				continue // skip suicide
			}
			// Avoid filling own 1-point enclosed eye unless capturing.
			if captured == 0 && myLibs <= 1 {
				scorePenalty := true
				for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
					nx, ny := x+d[0], y+d[1]
					if nx >= 0 && nx < b.size && ny >= 0 && ny < b.size && b.stones[ny*b.size+nx] == 0 {
						scorePenalty = false
					}
				}
				if scorePenalty {
					continue
				}
			}

			score := captured*100 + myLibs*3
			if starSet[idx] {
				score += 25
			}
			if b.last[0] >= 0 {
				dist := abs(x-b.last[0]) + abs(y-b.last[1])
				if dist == 1 {
					score += 18
				} else if dist == 2 {
					score += 12
				}
			}
			// Slight preference away from edge in early game.
			if x > 0 && x < b.size-1 && y > 0 && y < b.size-1 {
				score += 5
			}
			if score > bestScore {
				bestScore = score
				bestCoord = string(cols[x]) + strconv.Itoa(b.size-y)
			}
		}
	}
	return bestCoord
}

func abs(v int) int {
	if v < 0 {
		return -v
	}
	return v
}

func main() {
	rpc := flag.String("rpc", "http://127.0.0.1:26657", "Gno RPC URL")
	pkg := flag.String("pkg", "gno.land/r/g16v9vvxxrazds3h2sv54j4fpc6z5jjxzvd8ysdl/tengen", "Tengen realm path")
	gameID := flag.Uint64("game", 1, "Game ID to inspect and play")
	key := flag.String("key", "", "gnokey key name (required when -broadcast=true)")
	chainID := flag.String("chainid", "dev", "Chain ID for gnokey")
	gnokeyBin := flag.String("gnokey", "gnokey", "Path to gnokey executable")
	password := flag.String("password", os.Getenv("GNO_KEY_PASSWORD"), "Keyring password (defaults to $GNO_KEY_PASSWORD)")
	broadcast := flag.Bool("broadcast", false, "Broadcast chosen move via gnokey")
	flag.Parse()

	renderOut, err := abciQuery(*rpc, "vm/qrender", fmt.Sprintf("%s:game/%d", *pkg, *gameID))
	if err != nil {
		fmt.Fprintf(os.Stderr, "error querying game %d: %v\n", *gameID, err)
		os.Exit(1)
	}
	size := 9
	if m := regexp.MustCompile(`\((\d+)x\d+\)`).FindStringSubmatch(renderOut); len(m) == 2 {
		size, _ = strconv.Atoi(m[1])
	}

	sgfEval, err := abciQuery(*rpc, "vm/qeval", fmt.Sprintf("%s.GetGameSGF(%d)", *pkg, *gameID))
	if err != nil {
		fmt.Fprintf(os.Stderr, "error querying GetGameSGF(%d): %v\n", *gameID, err)
		os.Exit(1)
	}
	sgf := unquoteGnoEvalString(sgfEval)
	b := boardFromSGF(sgf, size)
	move := b.pickMove()

	fmt.Printf("Game #%d (%dx%d): selected move %s\n", *gameID, size, size, move)
	if !*broadcast {
		return
	}
	if *key == "" {
		fmt.Fprintln(os.Stderr, "-key is required with -broadcast")
		os.Exit(1)
	}

	fnName := "PlayMove"
	args := []string{
		"maketx", "call",
		"-pkgpath", *pkg,
		"-func", fnName,
		"-args", strconv.FormatUint(*gameID, 10),
	}
	if move == "PASS" {
		fnName = "Pass"
		args[5] = fnName
	} else {
		args = append(args, "-args", move)
	}
	args = append(args,
		"-gas-fee", "1000000ugnot",
		"-gas-wanted", "60000000",
		"-chainid", *chainID,
		"-remote", *rpc,
		"-broadcast",
	)
	if *password != "" {
		args = append(args, "-insecure-password-stdin")
	}
	args = append(args, *key)

	cmd := exec.Command(*gnokeyBin, args...)
	if *password != "" {
		cmd.Stdin = strings.NewReader(*password + "\n")
	}
	out, err := cmd.CombinedOutput()
	fmt.Print(string(out))
	if err != nil {
		fmt.Fprintf(os.Stderr, "gnokey failed: %v\n", err)
		os.Exit(1)
	}
}
