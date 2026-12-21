let guessesLeft = 9;
let score = 0;
let gaveUp = false;
let activeBox = null;
let validating = false;
let gridTransmitted = false;
let gamesPlayed = 0
let avgScore = 0
let totalScore = 0
let currentStreak = 0
let lastGamePlayed = 0
let threeStarGames = 0
const usedPlayers = new Set();
const invalidPlayers = {};


// INITIALIZATION
document.addEventListener("DOMContentLoaded", () => {
    setupPlayerBoxes();
    setupButtons();
    setupEscapeKey();
    setupOtherTabs();
    getSavedStats();
    restoreGame();

    updateScore();
    updateGuesses();
    if (!localStorage.getItem("jacksBoxesHelpSeen"))
    {
        showHelp();
    }
    
});

function currentGrid()
{
    return [...document.querySelectorAll(".player-box")]
        .map(box =>
            box.classList.contains("filled")
                ? box.textContent
                : null
        );
}

// Another tab saved this game: reload so this tab has the same boxes,
// instead of overwriting them with its own older copy
function setupOtherTabs()
{
    window.addEventListener("storage", event => {
        if (event.key === "jacksBoxesGrid" && localStorage.getItem("jacksBoxesPlayed") == gameNumber)
        {
            location.reload();
        }
    });
}

function saveGame() 
{
    // a page left open from an earlier game must not overwrite the current game's progress
    if (Number(localStorage.getItem("jacksBoxesPlayed")) > gameNumber)
    {
        return;
    }
    const grid = currentGrid();

    localStorage.setItem("jacksBoxesPlayed", gameNumber);
    localStorage.setItem("jacksBoxesScore", score);
    localStorage.setItem("jacksBoxesGuesses", guessesLeft);
    localStorage.setItem("jacksBoxesGrid", JSON.stringify(grid));
}
function restoreGame() 
{
    if (localStorage.getItem("jacksBoxesPlayed") != gameNumber)
    {
        // a new game: an old give up doesn't carry over (an older page leaves a newer game's alone)
        if (Number(localStorage.getItem("jacksBoxesPlayed")) < gameNumber)
        {
            localStorage.removeItem("jacksBoxesGaveUp");
        }
        return;
    }

    const savedGrid = JSON.parse(localStorage.getItem("jacksBoxesGrid") || "[]");

    document
        .querySelectorAll(".player-box")
        .forEach((box, index) => {

            const player = savedGrid[index];

            if (!player) {
                return;
            }

            box.textContent = player;
            box.classList.add("filled");

            usedPlayers.add(player);
        });

    score = parseInt(localStorage.getItem("jacksBoxesScore") || "0", 10);
    guessesLeft = parseInt(localStorage.getItem("jacksBoxesGuesses") || "9", 10);
    updateScore();
    updateGuesses();

    // Game was already finished
    if (score >= 9 || guessesLeft <= 0 || localStorage.getItem("jacksBoxesGaveUp"))
    {
        disableGame();
        // a game finished before player usage was tracked still gets counted (only once)
        savePlayerUsage();
        showGameOver();
    }
}

function getSavedStats()
{
    gamesPlayed = parseInt(localStorage.getItem("jacksBoxesGP") || "0", 10);
    totalScore = parseInt(localStorage.getItem("jacksBoxesTotal") || "0", 10);
    currentStreak  = parseInt(localStorage.getItem("jacksBoxesStreak") || "0", 10);
    lastGamePlayed  = parseInt(localStorage.getItem("jacksBoxesLastGP") || "0", 10);
    threeStarGames = parseInt(localStorage.getItem("jacksBoxesThreeStars") || "0", 10);

    if(gamesPlayed > 0)
    {
      avgScore = (totalScore / gamesPlayed).toFixed(2);
    }
    else
    {
      avgScore = 0;
    }
}

function saveStats()
{
    localStorage.setItem("jacksBoxesGP",gamesPlayed);
    localStorage.setItem("jacksBoxesTotal",totalScore);
    localStorage.setItem("jacksBoxesStreak",currentStreak);
    localStorage.setItem("jacksBoxesLastGP",lastGamePlayed);
    localStorage.setItem("jacksBoxesThreeStars",threeStarGames);
  
}

function updateStats()
{
  gamesPlayed+=1;
  totalScore+=score;
  avgScore = (totalScore / gamesPlayed).toFixed(2);;
  if(score==9)
  {
    threeStarGames+= 1;
  }
  if(gameNumber-lastGamePlayed==1)
  {
    currentStreak+= 1;
  }
  else
  {
    currentStreak = 1;
  }
  lastGamePlayed = gameNumber;
  
  saveStats();
  savePlayerUsage();
}

// PLAYER USAGE: how many times this browser has used each player, and the first game it used them in

function getPlayerUsage()
{
    try
    {
        return JSON.parse(localStorage.getItem("jacksBoxesPlayerUsage") || "{}");
    }
    catch (e)
    {
        return {};
    }
}

// the last game added to the usage counts, so a game is never counted twice
function lastUsageGame(usage)
{
    const saved = localStorage.getItem("jacksBoxesUsageGame");
    if (saved !== null)
    {
        return Number(saved);
    }
    // counts saved before this was tracked: the newest first game is the game they came from
    return Math.max(0, ...Object.values(usage).map(info => info.firstGame));
}

function savePlayerUsage()
{
    const usage = getPlayerUsage();
    if (lastUsageGame(usage) >= gameNumber)
    {
        return;
    }
    currentGrid().forEach(player => {
        if (!player)
        {
            return;
        }
        if (!usage[player])
        {
            usage[player] = { count: 0, firstGame: gameNumber };
        }
        usage[player].count += 1;
    });
    localStorage.setItem("jacksBoxesPlayerUsage", JSON.stringify(usage));
    localStorage.setItem("jacksBoxesUsageGame", gameNumber);
}

function buildPlayerUsage()
{
    const list = document.getElementById("myPlayerUsage");
    if (!list)
    {
        return;
    }
    list.innerHTML = "";

    // most used first, then the earliest first game, then by name (same order as the overall stats page)
    const usage = Object.entries(getPlayerUsage()).sort((a, b) =>
        b[1].count - a[1].count || a[1].firstGame - b[1].firstGame || a[0].localeCompare(b[0]));

    const unique = document.getElementById("myUniquePlayers");
    if (unique)
    {
        unique.textContent = usage.length;
    }

    if (usage.length === 0)
    {
        const empty = document.createElement("div");
        empty.className = "player-usage-row";
        empty.textContent = "Your player usage starts with your next game.";
        list.appendChild(empty);
        return;
    }

    usage.forEach(([player, info]) => {
        const row = document.createElement("div");
        row.className = "player-usage-row" + (info.firstGame === gameNumber ? " latest-player" : "");

        const name = document.createElement("span");
        name.className = "player-name";
        name.textContent = player;

        const count = document.createElement("span");
        count.className = "player-count";
        count.textContent = info.count;

        const first = document.createElement("span");
        first.className = "first-game";
        first.textContent = `Game #${info.firstGame}`;
        if (info.firstGame === gameNumber)
        {
            const badge = document.createElement("span");
            badge.className = "latest-badge";
            badge.textContent = "LATEST";
            first.appendChild(badge);
        }

        row.append(name, count, first);
        list.appendChild(row);
    });
}


// Player Search

function openSearch(box)
{

    if (!box || box.classList.contains("filled") || guessesLeft <= 0 || validating) {
        return;
    }

    closeSearch();
    activeBox = box;
    activeBox.classList.add("selected");
    const search = document.createElement("div");

    search.className = "player-search";

    search.innerHTML = `
        <input
            type="text"
            placeholder="Search for a player..."
            autocomplete="on"
        >

        <div class="player-list"></div>
    `;

    document.body.appendChild(search);
    const input = search.querySelector("input");
    const list = search.querySelector(".player-list");
    updatePlayerList(input, list);

    input.addEventListener(
        "input",
        () => {
            updatePlayerList(input, list);
        }
    );

    search.addEventListener(
        "click",
        event => {
            event.stopPropagation();
        }
    );

    positionSearch(search);

    requestAnimationFrame(() => {

        if (document.body.contains(search))
        {
            positionSearch(search);
            input.focus();
        }

    });
}


// =====================================================
// POSITION SEARCH
// =====================================================

function positionSearch(search)
{

    if (!search || !activeBox)
    {
        return;
    }

    if (!document.body.contains(activeBox))
    {
        closeSearch();
        return;
    }

    const rect = activeBox.getBoundingClientRect();

    const padding = 10;
    const gap = 8;

    const searchWidth =  Math.min(280, window.innerWidth - padding * 2);

    search.style.width = `${searchWidth}px`;

    // Force layout so height is accurate
    const searchHeight =  search.offsetHeight;

    // Default position: below box
    let left = rect.left;

    let top =
        rect.bottom + gap;

    if (left + searchWidth > window.innerWidth - padding)
    {
        left =  window.innerWidth -  searchWidth - padding;
    }

    if (left < padding)
    {
        left = padding;
    }

    if (top + searchHeight > window.innerHeight - padding
    ) {
        top = rect.top - searchHeight -  gap;
    }

    // If it doesn't fit above either,
    // keep it inside the viewport
    if (top < padding)
    {
        top = padding;
    }

    search.style.left = `${left}px`;

    search.style.top = `${top}px`;
}

// =====================================================
// SEARCH RESULTS
// =====================================================

function updatePlayerList(input, list) {

    list.innerHTML = "";

    if (!activeBox)
    {
        return;
    }

    const searchText = input.value.trim().toLowerCase();

    const row = activeBox.dataset.row;

    const col =  activeBox.dataset.col;

    const key = `${row},${col}`;

    availablePlayers.filter(player =>
            player
                .toLowerCase()
                .includes(searchText)
        )
        .forEach(player => {

            const option = document.createElement("div");
            option.className =  "player-option";
            const name = document.createElement("span");
            name.textContent =  player;
            option.appendChild(name);
            if (usedPlayers.has(player) ) 
            {
                addAlreadyUsed(option);
            }
            else if (invalidPlayers[key] && invalidPlayers[key].has(player))
            {
                name.classList.add("invalid-player");

            }
            else
            {
                addSelectButton(option, player);
            }
            list.appendChild(option);

        });
}


function addAlreadyUsed(option)
{

    const used =  document.createElement("span");

    used.className =
        "already-used";

    used.textContent =
        "Already Used";

    option.appendChild(used);
}

function addSelectButton(option, player)
{

    const button = document.createElement("button");

    button.className = "select-button";

    button.textContent =  "Select";


    button.addEventListener(
        "click",
        event => {

            event.stopPropagation();

            if (validating || !activeBox)
            {
                return;
            }

            const box = activeBox;

            validatePlayer(player, box);
        }
    );

    option.appendChild(button);
}

function closeSearch()
{

    const search = document.querySelector(".player-search");

    if (search)
    {
        search.remove();
    }

    if (activeBox)
    {
        activeBox.classList.remove("selected");

    }

    activeBox = null;
}

async function validatePlayer(player, box)
{

    if (!box || guessesLeft <= 0 || validating)
    {
        return;
    }

    validating = true;
    const row = box.dataset.row;
    const col = box.dataset.col;
    let response;

    try
    {
        response = await fetch(
                "/jacksboxes",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify({player, row, col, gameNumber, grid: currentGrid()})
                }
            );

    }
    catch (error)
    {

        console.error("Validation request failed:",error);
        validating = false;
        return;
    }

    let result;

    try
    {
        result =  await response.json();
    }
    catch (error)
    {

        console.error("Invalid response from server:",error);
        validating = false;
        return;
    }


    // The game changed since the page loaded, or this player is already in a box
    // (another tab): reload to the current game instead of using up a guess
    if (result.stale || result.used)
    {
        location.reload();
        return;
    }

    guessesLeft--;
    updateGuesses();

    if (result.valid)
    {

        handleCorrectPlayer(player, box);
        saveGame();
        validating = false;

        if (score >= 9 || guessesLeft <= 0)
        {
            endGame();
        }

        return;
    }

    handleInvalidPlayer(player, row, col);
    saveGame();

    validating = false;
    if (guessesLeft <= 0) {
        endGame();
    }
}

function handleCorrectPlayer(player, box)
{
    box.textContent = player;
    box.classList.add("filled");
    usedPlayers.add(player);

    score++;
    updateScore();
    closeSearch();
}


function handleInvalidPlayer(player, row, col)
{

    const key = `${row},${col}`;


    if (!invalidPlayers[key]) 
    {
        invalidPlayers[key] =  new Set();
    }

    invalidPlayers[key].add(player);
    const search = document.querySelector(".player-search");


    if (!search)
    {
        return;
    }


    search.querySelectorAll(".player-option")
        .forEach(option => {
            const name =  option.querySelector("span");

            if (!name || name.textContent !== player)
            {
                return;
            }

            name.classList.add("invalid-player");


            option.querySelector(".select-button")
                ?.remove();
        });
}


// =====================================================
// GAME STATE
// =====================================================

function updateScore()
{

    const element =  document.getElementById("score");

    if (element)
    {
        element.textContent = `${score}/9`;

    }
}
function updateGuesses()
{

    const element =  document.getElementById("guessesLeft");

    if (element)
    {
        element.textContent =  guessesLeft;
    }
}

function disableGame()
{

    document.querySelectorAll(".player-box")
        .forEach(box => {

            box.style.pointerEvents =
                "none";

        });

    const giveUp = document.getElementById("giveUp");

    if (giveUp)
    {
        giveUp.disabled =  false;
        giveUp.textContent = "Show Stats";
        giveUp.classList.add("show-score-button");
    }
}

async function endGame()
{

    closeSearch();
    disableGame();
    saveGame();
    updateStats();

    const transmitted = await transmitGrid();

    if (transmitted)
    {
        showGameOver();
    }
}

function showGameOver()
{

    saveGame();
    const title =  document.getElementById("gameOverTitle");
    if (title)
    {
        title.textContent = `Jack's Boxes #${gameNumber}`;
    }

    const finalScore =  document.getElementById("finalScore");
    if (finalScore)
    {
        if(score==9)
        {
          finalScore.innerHTML = `${score}/9<br>⭐⭐⭐`;
        }
        else if(score>=6)
        {
          finalScore.innerHTML = `${score}/9<br>⭐⭐`;
        }
        else if(score>=3)
        {
          finalScore.innerHTML = `${score}/9<br>⭐`;
        }
        else
        {
          finalScore.innerHTML = `${score}/9`;
        }
    }

    const gpnum =  document.getElementById("gpNum");
    gpnum.innerHTML = `${gamesPlayed}`;
    
    const streakNum =  document.getElementById("streakNum");
    streakNum.innerHTML = `${currentStreak}`;
    
    const avgScoreNum =  document.getElementById("avgScoreNum");
    avgScoreNum.innerHTML = `${avgScore}`;
    
    const threeStarsNum =  document.getElementById("threeStarsNum");
    threeStarsNum.innerHTML = `${threeStarGames}`;

    updateScore();
    updateGuesses();
    buildResultGrid();
    buildPlayerUsage();
    showPossibleAnswers();

    const modal = document.getElementById("gameOverModal");
    if (modal)
    {
        modal.style.display =  "flex";
    }
}


function buildResultGrid()
{

    const resultGrid = document.getElementById("resultGrid");
    if (!resultGrid)
    {
        return;
    }


    resultGrid.innerHTML ="";


    for (let row = 0; row < 3;row++)
    {
        for (let col = 0; col < 3; col++)
        {
            const resultBox = document.createElement("div");
            resultBox.className = "result-box";
            const box = document.querySelector(`.player-box[data-row="${row}"][data-col="${col}"]`);

            if (box?.classList.contains("filled"))
            {
                resultBox.classList.add("correct");
            }
            resultGrid.appendChild(resultBox);

        }

    }
}


async function copyScore()
{

    let result = "";
    for (let row = 0; row < 3; row++)
    {
        for (let col = 0; col < 3; col++)
        {
            const box =  document.querySelector(`.player-box[data-row="${row}"][data-col="${col}"]`);
            result += box?.classList.contains("filled") ? "🟥" : "⬜";
        }
        result += "\n";

    }

    let text = `Jack's Boxes #${gameNumber} - ${score}/9:\n\n${result}\nPlay: ${window.location.origin}/jacksboxes`;
    if(score==9)
    {
      text = `Jack's Boxes #${gameNumber} - ⭐${score}/9⭐:\n\n${result}\nPlay: ${window.location.origin}/jacksboxes`;
    }

    try
    {
        await navigator.clipboard.writeText(text);
        const button = document.getElementById("copyScore");

        if (!button)
        {
            return;
        }

        button.textContent = "Copied!";


        setTimeout(() => {

            button.textContent =
                "Copy Score";

        }, 1500);


    }
    catch (error)
    {

        console.error(
            "Could not copy score:",
            error
        );

    }
}


function showPossibleAnswers()
{

    const grid =  document.getElementById("possibleGrid");

    if (!grid)
    {
        return;
    }

    grid.innerHTML = "";


    possibleAnswers.forEach(
        (answers, index) => {

            const box =
                document.createElement(
                    "div"
                );


            box.className =  "possible-box";


            box.textContent = answers.length;


            box.dataset.index = index;


            box.addEventListener(
                "click",
                () => {

                    showAnswers(index, answers);
                }
            );


            grid.appendChild(box);

        }
    );
}

function showAnswers(index, answers)
{

    const modal =  document.getElementById("answersModal");
    const title = document.getElementById("answersTitle");
    const list = document.getElementById("answersList");

    if (!modal || !title || !list)
    {
        return;
    }

    title.textContent = `Possible Answers (${answers.length})`;

    list.innerHTML =  "";


    if (!answers.length)
    {

        const item =  document.createElement( "div");
        item.className = "answer-item";

        item.textContent = "No possible answers.";


        list.appendChild(item);

    }
    else
    {

        answers.forEach(answer => {

                const item =
                    document.createElement(
                        "div"
                    );

                item.className =  "answer-item";
                item.textContent =  answer;

                list.appendChild(item);

            }
        );

    }

    modal.style.display = "flex";
}


function setupPlayerBoxes()
{
    document.querySelectorAll(".player-box")
        .forEach(box => {

            box.addEventListener(
                "click",
                event => {

                    event.stopPropagation();
                    if (!box.classList.contains("filled") && guessesLeft > 0 && !validating)
                    {
                        openSearch(box);
                    }
                }
            );

        });


    // Close search when clicking outside
    document.addEventListener(
        "click",
        event => {

            if (!activeBox)
            {
                return;
            }

            const search = document.querySelector(".player-search");

            if (search && search.contains(event.target))
            {
                return;
            }


            if (activeBox.contains(event.target))
            {
                return;
            }

            closeSearch();

        }
    );
}

function setupButtons()
{

    document.getElementById("copyScore")?.addEventListener("click",copyScore);
    document.getElementById("giveUp")?.addEventListener("click",handleGiveUp);

    document.getElementById("closeGameOver")?.addEventListener(
            "click",
            () => {

                const modal =document.getElementById("gameOverModal");
                if (modal)
                {
                    modal.style.display = "none";
                }

            }
        );


    document.getElementById("closeAnswers")?.addEventListener(
            "click",
            () => {

                const modal =  document.getElementById("answersModal");
                if (modal)
                {
                    modal.style.display = "none";

                }

            }
        );
        
       
    document.getElementById("helpButton")?.addEventListener("click", showHelp);
    document.getElementById("closeHelp")?.addEventListener("click", closeHelp);

}

// =====================================================
// HELP
// =====================================================

function showHelp()
{
    const modal = document.getElementById("helpModal");

    if (modal)
    {
        modal.style.display = "flex";
    }
}


function closeHelp()
{
    const modal = document.getElementById("helpModal");

    if (modal)
    {
        modal.style.display = "none";
    }

    // Remember that the user has seen the help
    localStorage.setItem("jacksBoxesHelpSeen", "true");
}

function handleGiveUp()
{

      const button = document.getElementById("giveUp");
        
      if (button?.classList.contains("show-score-button"))
      {
          showGameOver();
          return;
      }
      
      if (confirm("Are you sure you want to Give Up?") == true)
      {
        gaveUp = true;
        localStorage.setItem("jacksBoxesGaveUp", "true");
        endGame();
      }
}

function setupEscapeKey()
{

    document.addEventListener(
        "keydown",
        event => {

            if (event.key !== "Escape")
            {
                return;
            }

            const answersModal = document.getElementById("answersModal");
            const gameOverModal = document.getElementById("gameOverModal");

            if (answersModal && answersModal.style.display === "flex")
            {
                answersModal.style.display = "none";
                return;
            }

            // Close game over
            if (gameOverModal && gameOverModal.style.display === "flex")
            {
                gameOverModal.style.display =  "none";
                return;
            }
            // Close search
            if (activeBox)
            {
                closeSearch();
            }
            
            const helpModal =  document.getElementById("helpModal");

            if (helpModal && helpModal.style.display === "flex")
            {
                closeHelp();
                return;
            }

        }
    );
}

async function transmitGrid()
{
    if (gridTransmitted)
    {
        return true;
    }

    gridTransmitted = true;

    const grid = currentGrid();

    const timestamp = new Date().toISOString();

    try
    {
        const response = await fetch(
            "/jacksboxes",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    type: 'gameEnd',
                    gameNumber: gameNumber,
                    grid: grid,
                    score: score,
                    gaveup:gaveUp,
                    guessesLeft: guessesLeft,
                    timestamp: timestamp
                })
            }
        );

        if (!response.ok)
        {
            throw new Error(`Server returned ${response.status}`);
        }

        console.log("Game end transmitted");
        const statsData = await response.json();

        updateGameOverStats(statsData);

        return true;
    }
    catch (error)
    {
        gridTransmitted = false;
        console.error("Failed to transmit game end:", error);
        return false;
    }
}

function updateGameOverStats(statsData)
{
    const statCards = document.querySelectorAll('.game-over-stats .jacks-stat-value');

    if (statCards.length >= 2)
    {
        statCards[0].textContent = statsData.numGames;
        statCards[1].textContent = statsData.avgScore;
    }

    const successTable = document.getElementById('successGrid');
    const successGrid = statsData.successGrid;

    if (successTable && successGrid)
    {
        const tbody = successTable.querySelector('tbody');
        tbody.innerHTML = '';

        successGrid.data.forEach((row, index) =>
        {
            const tr = document.createElement('tr');

            const rowHeader = document.createElement('th');
            rowHeader.textContent = successGrid.index[index];
            tr.appendChild(rowHeader);

            row.forEach(value =>
            {
                const td = document.createElement('td');

                const span = document.createElement('span');
                span.className = 'grid-value';
                span.textContent = `${value}%`;

                td.appendChild(span);
                tr.appendChild(td);
            });

            tbody.appendChild(tr);
        });
    }

    const popularTable = document.getElementById('popularGrid');
    const popularGrid = statsData.mostPopularGrid;

    if (popularTable && popularGrid)
    {
        const tbody = popularTable.querySelector('tbody');
        tbody.innerHTML = '';

        popularGrid.data.forEach((row, index) =>
        {
            const tr = document.createElement('tr');

            const rowHeader = document.createElement('th');
            rowHeader.textContent = popularGrid.index[index];
            tr.appendChild(rowHeader);

            row.forEach(value =>
            {
                const td = document.createElement('td');

                if (value)
                {
                    const player = document.createElement('span');
                    player.className = 'grid-player';
                    player.textContent = value.player;

                    const percentage = document.createElement('span');
                    percentage.className = 'grid-percentage';
                    percentage.textContent = `${value.percentage}%`;

                    td.appendChild(player);
                    td.appendChild(percentage);
                }
                else
                {
                    const empty = document.createElement('span');
                    empty.className = 'grid-empty';
                    empty.textContent = '—';
                    td.appendChild(empty);
                }

                tr.appendChild(td);
            });

            tbody.appendChild(tr);
        });
    }

    if (statsData.scoreDistribution && window.scoreDistributionChart)
    {
        const scores = statsData.scoreDistribution.map(item => item.score);
        const counts = statsData.scoreDistribution.map(item => item.count);

        window.scoreDistributionChart.data.labels = scores;
        window.scoreDistributionChart.data.datasets[0].data = counts;
        window.scoreDistributionChart.update('none');
    }
}

function repositionSearch()
{

    const search = document.querySelector(".player-search");


    if (search && activeBox)
    {
        positionSearch(search);

    }
}


Chart.defaults.font.family = 'Quicksand';

const scores = scoreData.map(item => item.score);
const counts = scoreData.map(item => item.count);

window.scoreDistributionChart = new Chart(document.getElementById('scoreDistributionChart'), {
    type: 'bar',

    data: {
        labels: scores,
        datasets: [{
            label: 'Games',
            data: counts,
            backgroundColor: '#cc0000',
            borderRadius: 5
        }]
    },

    options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                display: false
            }
        },

        scales: {
            x: {
                title: {
                    display: true,
                    text: 'Score'
                },
                ticks: {
                    stepSize: 1
                }
            },

            y: {
                beginAtZero: true,
                ticks: {
                    stepSize: 1
                },
                title: {
                    display: true,
                    text: 'Games'
                }
            }
        }
    }
});

window.addEventListener("resize", repositionSearch);
window.addEventListener("scroll", repositionSearch);