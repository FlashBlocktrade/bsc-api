// Read one private transaction hint and save the top-level hash for bidding.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"strings"
	"time"
)

func main() {
	if len(os.Args) != 1 {
		log.Fatal("run without arguments")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	if err := run(ctx); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context) error {
	apiKey := os.Getenv("FLASH_BLOCK_API_KEY")
	if apiKey == "" {
		return fmt.Errorf("set FLASH_BLOCK_API_KEY")
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodGet, "https://bscbuilder.flashblock.trade/stream", nil)
	if err != nil {
		return err
	}
	req.Header.Set("Accept", "text/event-stream")
	req.Header.Set("Authorization", "Bearer "+apiKey)
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("subscribe failed: %s", resp.Status)
	}

	// Ignore heartbeats and join data lines from the same event. A blank line ends the event.
	scanner := bufio.NewScanner(resp.Body)
	scanner.Buffer(nil, 4<<20)
	var lines []string
	for scanner.Scan() {
		line := scanner.Text()
		if data, ok := strings.CutPrefix(line, "data:"); ok {
			lines = append(lines, strings.TrimPrefix(data, " "))
		}
		if line == "" && len(lines) > 0 {
			event := strings.Join(lines, "\n")
			if !json.Valid([]byte(event)) {
				return fmt.Errorf("invalid event JSON")
			}
			fmt.Println(event)
			return nil
		}
	}
	if err := scanner.Err(); err != nil {
		return err
	}
	return fmt.Errorf("stream closed before first opportunity")
}
