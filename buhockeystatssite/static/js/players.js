console.log("loading players.js");

document.addEventListener("DOMContentLoaded", function(event) {
  var alterClass = function() {
    var ww = document.body.clientWidth;
    if (ww < 800) {
      $('#offcanvasPlayersFilters').addClass('offcanvas');
      $('#offcanvasPlayersFilters').addClass('offcanvas-start');
      $('#offcanvasPlayersFilters').removeClass('sidebar-buhs');
      $('#ocPlayerHeader').removeClass('sidebar-header-center');
      $('#offcanvasPlayersFilters').css("display", "flex");
 
    } else if (ww >= 801) {
      $('#offcanvasPlayersFilters').removeClass('offcanvas');
      $('#offcanvasPlayersFilters').removeClass('offcanvas-start');
      $('#offcanvasPlayersFilters').addClass('sidebar-buhs');
      $('#ocPlayerHeader').addClass('sidebar-header-center');
    };
  };
  $(window).resize(function(){
    alterClass();
  });
  //Fire it when the page first loads:
  alterClass();
});

initializeFilters();
function onKeydown(event) {
    if (event.key === "Enter") {
        event.preventDefault(); // Prevent form submission
        submitForm();
    }
}

function onClick() {
    if (hiddenDiv.style.display === "none" || hiddenDiv.style.display === "") {
        hiddenDiv.style.display = "block";
    } else {
        hiddenDiv.style.display = "none";
    }
}

function clearFilters(event) {
    document.getElementById("pos").value = "all";
    document.getElementById("yr").value = "all";
    document.getElementById("season").value = "all";
    document.getElementById("opponent").value = "all";
    document.getElementById("arena").value = "all";
    document.getElementById("location").value = "all";
    document.getElementById("result").value = "all";
    document.getElementById("tourney").value = "all";
    document.getElementById("city").value = "all";
    document.getElementById("state").value = "all";
    document.getElementById("country").value = "all";
     document.getElementById("draftStatus").value = "all";

    if (document.getElementById("gender").value === "Womens") {
        document.getElementById("seasonStart").value = "2005-06";
        document.getElementById("proLabel").textContent = "PWHLers Only";
    } else {
        const option = document.createElement("option");
        option.value = "1917-18";
        option.textContent = "1917-18";
        document.getElementById("seasonStart").appendChild(option);
        document.getElementById("seasonStart").value = "1917-18";
        document.getElementById("proLabel").textContent = "NHLers Only";
    }

    document.getElementById("seasonEnd").value = "2026-27";
    if(document.getElementById("seasonEnd").value===""){
      document.getElementById("seasonEnd").value = "2026-27";
    }
    document.getElementById("sortval").value = "";
    document.getElementById("isAscending").value = "";
    document.getElementById("name").value = "";
    document.getElementById("number").value = "";
    document.getElementById("date").value = "";
    document.getElementById("month").value = "0";
    document.getElementById("day").value = "0";
    document.getElementById("dow").value = "-1";
    document.getElementById("group").value = "";
    document.getElementById("streak").value = "pts";
    document.getElementById("firstn").value = "";
    document.getElementById("firstnstat").value = "gp";
    // Goal Times
    document.getElementById("period").value = "all";
    document.getElementById("goaltype").value = "all";
    document.getElementById("timeop").value = "==";
    document.getElementById("goaltime").value = "";
    document.getElementById("scorer").value = "";
    document.getElementById("assister").value = "";
    document.getElementById("clutch").checked = false;
    document.getElementById("clutchStatus").value = "false";
    document.getElementById("gwg").checked = false;
    document.getElementById("gwgStatus").value = "false";
    // Reset Min Filters
    document.getElementById("gpmin").value = "";
    document.getElementById("goalmin").value = "";
    document.getElementById("assistmin").value = "";
    document.getElementById("ptsmin").value = "";
    document.getElementById("pensmin").value = "";
    document.getElementById("pimmin").value  = "";
    document.getElementById("minsmin").value = "";
    document.getElementById("gamin").value = "";
    document.getElementById("savesmin").value = "";
    document.getElementById("gpop").value = "==";
    document.getElementById("goalop").value = "==";
    document.getElementById("assistop").value = "==";
    document.getElementById("ptsop").value = "==";
    document.getElementById("pensop").value = "==";
    document.getElementById("pimop").value  = "==";
    document.getElementById("minsop").value = "==";
    document.getElementById("gaop").value = "==";
    document.getElementById("savesop").value = "==";
    
    // Draft Stuff
    document.getElementById("rdop").value = "==";
    document.getElementById("pirop").value = "==";
    document.getElementById("pickop").value = "==";
    document.getElementById("rdmin").value = "==";
    document.getElementById("pirmin").value = "";
    document.getElementById("pickmin").value = "";
    
    if(event!=null){
      event.preventDefault();
      submitForm("true");
    }
}

function initializeFilters() {
    const nameInput = document.getElementById("name");
    nameInput.addEventListener("keydown", onKeydown);

    const numberInput = document.getElementById("number");
    numberInput.addEventListener("keydown", onKeydown);

    const dateInput = document.getElementById("date");
    dateInput.addEventListener("keydown", onKeydown);
    
    document.getElementById("gpmin").addEventListener("keydown", onKeydown);
    document.getElementById("goalmin").addEventListener("keydown", onKeydown);
    document.getElementById("assistmin").addEventListener("keydown", onKeydown);
    document.getElementById("ptsmin").addEventListener("keydown", onKeydown);
    document.getElementById("pensmin").addEventListener("keydown", onKeydown);
    document.getElementById("pimmin").addEventListener("keydown", onKeydown);
    document.getElementById("minsmin").addEventListener("keydown", onKeydown);
    document.getElementById("gamin").addEventListener("keydown", onKeydown);
    document.getElementById("savesmin").addEventListener("keydown", onKeydown);
    document.getElementById("rdmin").addEventListener("keydown", onKeydown);
    document.getElementById("pirmin").addEventListener("keydown", onKeydown);
    document.getElementById("pickmin").addEventListener("keydown", onKeydown);
    document.getElementById("goaltime").addEventListener("keydown", onKeydown);
    document.getElementById("scorer").addEventListener("keydown", onKeydown);
    document.getElementById("assister").addEventListener("keydown", onKeydown);

    document
        .getElementById("resetButton")
        .addEventListener("click", clearFilters);

    // Hide all season stats
    const seasStatsElements = document.getElementsByClassName("season-stats");

    // Hide all stats elements
    for (let i = 0; i < seasStatsElements.length; i++) {
        seasStatsElements[i].classList.add("hidden");
    }
    
       // Hide all season stats
    const gameStatsElements = document.getElementsByClassName("game-stats");

    // Hide all stats elements
    for (let i = 0; i < gameStatsElements.length; i++) {
        gameStatsElements[i].classList.add("hidden");
    }
    document.getElementById("streakDiv").hidden = true;
    document.getElementById("streakMinDiv").hidden = true;
    var positionSelect = document.querySelector(
        'select[name="position"]'
    );
    var typeSelect = document.querySelector('select[name="type"]');
    var streakOption = typeSelect.querySelector('option[value="streak"]');
        if (positionSelect.value === "goalie") {
        document.getElementById("posDiv").hidden = true;
        document.getElementById("goalDiv").hidden = true;
        document.getElementById("assistsDiv").hidden = true;
        document.getElementById("ptsDiv").hidden = true;
        streakOption.hidden = true;
        document.getElementById("gaDiv").hidden = false;
        document.getElementById("savesDiv").hidden = false;
        document.getElementById("minsDiv").hidden = false;
        document.getElementById("resultDiv").hidden = false;
    } else {
        document.getElementById("posDiv").hidden = false;
        document.getElementById("goalDiv").hidden = false;
        document.getElementById("assistsDiv").hidden = false;
        document.getElementById("ptsDiv").hidden = false;
        streakOption.hidden = false;
        document.getElementById("gaDiv").hidden = true;
        document.getElementById("savesDiv").hidden = true;
        document.getElementById("minsDiv").hidden = true;
        document.getElementById("resultDiv").hidden = true;
    }
    if(typeSelect.value === "game" || positionSelect.value === "goalie")
    {
        document.getElementById("pensDiv").hidden = true;
        document.getElementById("pimDiv").hidden = true;
      
    }
    else{
        document.getElementById("pensDiv").hidden = false;
        document.getElementById("pimDiv").hidden = false;
    }
    var capsCheckbox = document.getElementById("showCaps");
    var capsCheckboxState = document.getElementById("showCapsStatus");
    capsCheckbox.checked = capsCheckboxState.value === "false";
    
    var prosCheckbox = document.getElementById("showPros");
    var prosCheckboxState = document.getElementById("showProsStatus");
    prosCheckbox.checked = prosCheckboxState.value === "false";
    
    var transfersCheckbox = document.getElementById("showTransfers");
    var transfersCheckboxState = document.getElementById("showTransfersStatus");
    transfersCheckbox.checked = transfersCheckboxState.value === "false";
    
    
    var bioCheckbox = document.getElementById("showBioData");
    var bioCheckboxState = document.getElementById("showBioDataStatus");
    bioCheckbox.checked = bioCheckboxState.value === "false";
    
    const showBioData = document.getElementById("showBioData").checked;
    document.querySelectorAll(".bio-data").forEach(function(element) {
        element.style.display = showBioData ? "" : "none";
    });
    
    var draftCheckbox = document.getElementById("showDraftData");
    var draftCheckboxState = document.getElementById("showDraftDataStatus");
    draftCheckbox.checked = draftCheckboxState.value === "false";
    
    const showDraftData = document.getElementById("showDraftData").checked;
    document.querySelectorAll(".draft-data").forEach(function(element) {
        element.style.display = showDraftData ? "" : "none";
    });
    
    const group = document.getElementById("group");
    const selectedOption = group.options[group.selectedIndex];

    if (selectedOption && selectedOption.style.display === "none") {
        group.value = "";
    }
    clearFilters();
}

// Filter requests can finish out of order (big results take longer to build),
// so only the most recent request is allowed to update the page.
var latestRequestId = 0;
var resetPending = false;
// dropdowns whose options are rebuilt from the server after a reset
const REBUILT_DROPDOWNS = ["season", "seasonStart", "seasonEnd", "opponent", "arena", "tourney", "city", "state", "country", "draftedTeam"];

// Replace a dropdown's choices with "All" + values, keeping the current choice if it is still there
function refreshDropdown(id, values) {
    const select = document.getElementById(id);
    const current = select.value;
    $(select).empty().append($("<option>", { value: "all", text: "All" }));
    $.each(values, function (index, item) {
        $(select).append($("<option>", { value: item, text: item }));
    });
    select.value = values.includes(current) ? current : "all";
}

function submitForm(reset = "false") {
    const requestId = ++latestRequestId;
    if (reset === "true") {
        resetPending = true; // keep the dropdown refresh even if a newer request replaces this one
    }
    const formData = $("#playerForm").serialize();

    $.ajax({
        url: $("#playerForm").attr("action"),
        method: $("#playerForm").attr("method"),
        data: formData,
        success: function (response) {
            if (requestId !== latestRequestId) {
                return; // a newer filter request was sent, ignore this older response
            }
            $("#statTable").html(response.statTable);
            $("#sortval").value = response.sortval;

            if (resetPending) {
                resetPending = false;
                // Rebuilding the dropdowns below empties them. If a filter was picked
                // while the reset was still loading, this response already includes it,
                // so put those choices back afterwards instead of quietly showing "All"
                // (which the next filter change would send).
                const keptValues = {};
                REBUILT_DROPDOWNS.forEach(function (id) {
                    keptValues[id] = document.getElementById(id).value;
                });
                const selectSeasElement = $("#season");
                selectSeasElement.empty();
                selectSeasElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.season_values, function (index, item) {
                    selectSeasElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });

                const selectseasStartElement = $("#seasonStart");
                selectseasStartElement.empty();
                $.each(response.season_values, function (index, item) {
                    selectseasStartElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });

                const selectseasEndElement = $("#seasonEnd");
                selectseasEndElement.empty();
                $.each(response.season_values, function (index, item) {
                    selectseasEndElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                document.getElementById("seasonEnd").value = response.season_values[response.season_values.length-1];
                document.getElementById("seasonEnd").text = response.season_values[response.season_values.length-1];

                const selectOppElement = $("#opponent");
                selectOppElement.empty();
                selectOppElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.opponents_values, function (index, item) {
                    selectOppElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                
                const selectArenaElement   = $("#arena");
                selectArenaElement.empty();
                selectArenaElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.arena_values, function (index, item) {
                    selectArenaElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                
                const selectTourneyElement   = $("#tourney");
                selectTourneyElement.empty();
                selectTourneyElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.tourney_values, function (index, item) {
                    selectTourneyElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                const selectCityElement   = $("#city");
                selectCityElement.empty();
                selectCityElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.city_values, function (index, item) {
                    selectCityElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                const selectStateElement   = $("#state");
                selectStateElement.empty();
                selectStateElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.state_values, function (index, item) {
                    selectStateElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                const selectCountryElement   = $("#country");
                selectCountryElement.empty();
                selectCountryElement.append(
                    $("<option>", {
                        value: "all",
                        text: "All",
                    })
                );
                $.each(response.country_values, function (index, item) {
                    selectCountryElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });
                
                const selectDraftedTeamElement   = $("#draftedTeam");
                    selectDraftedTeamElement.empty();
                    selectDraftedTeamElement.append(
                        $("<option>", {
                            value: "all",
                            text: "All",
                        })
                    );
                $.each(response.drafted_teams_values, function (index, item) {
                    selectDraftedTeamElement.append(
                        $("<option>", {
                            value: item,
                            text: item,
                        })
                    );
                });

                REBUILT_DROPDOWNS.forEach(function (id) {
                    const select = document.getElementById(id);
                    if ([...select.options].some(function (o) { return o.value === keptValues[id]; })) {
                        select.value = keptValues[id];
                    }
                });
            }

            if (document.getElementById("sortval").value) {
                var thElements = document.getElementsByTagName("th");
                var clickedText = document.getElementById("sortval").value;

                for (var i = 0; i < thElements.length; i++) {
                    var th = thElements[i];
                    var thText = th.textContent || th.innerText;
                    if (thText === clickedText) {
                        var arrow = th.querySelector(".arrow");
                        arrow = document.createElement("span");
                        arrow.className = "arrow";
                        if (
                            document.getElementById("isAscending").value === ""
                        ) {
                            arrow.innerHTML = "";
                        } else {
                            if (
                                document.getElementById("isAscending").value ===
                                "false"
                            ) {
                                arrow.innerHTML = "▲"; // Up arrow unicode
                            } else {
                                arrow.innerHTML = "▼"; // down arrow unicode
                            }
                            th.appendChild(arrow);
                            th.innerHTML += " ";
                        }
                    }
                }
            }

            var positionSelect = document.querySelector(
                'select[name="position"]'
            );
            var typeSelect = document.querySelector('select[name="type"]');
            var seasonStats = document.getElementsByClassName("season-stats");
            var gameStats = document.getElementsByClassName("game-stats");
            var streakOption = typeSelect.querySelector('option[value="streak"]');
            // Hide all season stats
            const seasStatsElements = document.getElementsByClassName("season-stats");

            // Hide all stats elements
            for (let i = 0; i < seasStatsElements.length; i++) {
                seasStatsElements[i].classList.add("hidden");
            }
            
               // Hide all season stats
            const gameStatsElements = document.getElementsByClassName("game-stats");

            // Hide all stats elements
            for (let i = 0; i < gameStatsElements.length; i++) {
                gameStatsElements[i].classList.add("hidden");
            }
            // Show stats elements based on the selected type
            if (typeSelect.value === "season") {
                for (let i = 0; i < seasonStats.length; i++) {
                    seasonStats[i].classList.remove("hidden");
                }
            } else if (typeSelect.value === "game") {
                // Do nothing for game stats
                for (let i = 0; i < gameStats.length; i++) {
                    gameStats[i].classList.remove("hidden");
                }
            }
            if(document.getElementById("group").value != "" && document.getElementById("group").value != "opponent")
            {
                document.getElementById("gpDiv").hidden = true;
                document.getElementById("goalDiv").hidden = true;
                document.getElementById("assistsDiv").hidden = true;
                document.getElementById("ptsDiv").hidden = true;
                document.getElementById("gaDiv").hidden = true;
                document.getElementById("savesDiv").hidden = true;
                document.getElementById("minsDiv").hidden = true;
                document.getElementById("pensDiv").hidden = true;
                document.getElementById("pimDiv").hidden = true;  
            } else {
              if (positionSelect.value === "goalie") {
                  document.getElementById("gpDiv").hidden = false;
                  document.getElementById("posDiv").hidden = true;
                  document.getElementById("goalDiv").hidden = true;
                  document.getElementById("assistsDiv").hidden = true;
                  document.getElementById("ptsDiv").hidden = true;
                  streakOption.hidden = true;
                  document.getElementById("gaDiv").hidden = false;
                  document.getElementById("savesDiv").hidden = false;
                  document.getElementById("minsDiv").hidden = false;
                  document.getElementById("pensDiv").hidden = true;
                  document.getElementById("pimDiv").hidden = true;
              } else {
                  document.getElementById("gpDiv").hidden = false;
                  document.getElementById("posDiv").hidden = false;
                  document.getElementById("goalDiv").hidden = false;
                  document.getElementById("assistsDiv").hidden = false;
                  document.getElementById("ptsDiv").hidden = false;
                  streakOption.hidden = false;
                  document.getElementById("gaDiv").hidden = true;
                  document.getElementById("savesDiv").hidden = true;
                  document.getElementById("minsDiv").hidden = true;
                  document.getElementById("pensDiv").hidden = false;
                  document.getElementById("pimDiv").hidden = false;
              }
              if(typeSelect.value === "game")
              {
                  document.getElementById("gpDiv").hidden = true;
                  document.getElementById("pensDiv").hidden = true;
                  document.getElementById("pimDiv").hidden = true;
                
              }
            }
            // the result (goalie decision) filter is only for goalies
            document.getElementById("resultDiv").hidden = positionSelect.value !== "goalie";
            if(typeSelect.value === "streak")
            {
              document.getElementById("streakDiv").hidden = false;
              document.getElementById("streakMinDiv").hidden = false;
              document.getElementById("positionDiv").hidden = true;
              // streaks can be limited to a location or arena
              document.querySelectorAll("#locDiv, #locDiv .game-stats, #arenaDiv, #arenaDiv .game-stats").forEach(function (el) {
                  el.classList.remove("hidden");
              });
              document.getElementById("gpDiv").hidden = true;
              document.getElementById("goalDiv").hidden = true;
              document.getElementById("assistsDiv").hidden = true;
              document.getElementById("ptsDiv").hidden = true;
              document.getElementById("gaDiv").hidden = true;
              document.getElementById("savesDiv").hidden = true;
              document.getElementById("minsDiv").hidden = true;
              document.getElementById("pensDiv").hidden = true;
              document.getElementById("pimDiv").hidden = true;
            }
            else
            {
              document.getElementById("streakDiv").hidden = true;
              document.getElementById("streakMinDiv").hidden = true;
              document.getElementById("positionDiv").hidden = false;
            }
            
            const showBioData = document.getElementById("showBioData").checked;
            document.querySelectorAll(".bio-data").forEach(function(element) {
                element.style.display = showBioData ? "" : "none";
            });
            
            // the bio lists only come back while Bio Data is switched on
            if (response.city_values && response.city_values.length) {
                refreshDropdown("city", response.city_values);
            }
            if (response.state_values && response.state_values.length) {
                refreshDropdown("state", response.state_values);
            }
            if (response.country_values && response.country_values.length) {
                refreshDropdown("country", response.country_values);
            }

            const showDraftData = document.getElementById("showDraftData").checked;
            document.querySelectorAll(".draft-data").forEach(function(element) {
                element.style.display = showDraftData ? "" : "none";
            });
            
            // the drafted team list only comes back while Draft Data is switched on
            if (response.drafted_teams_values && response.drafted_teams_values.length) {
                refreshDropdown("draftedTeam", response.drafted_teams_values);
            }
            const group = document.getElementById("group");
            const selectedOption = group.options[group.selectedIndex];

            if (selectedOption && selectedOption.style.display === "none") {
                group.value = "";
            }
            showGoalTimesFilters();
            // First N is for skater game stats; its box only shows when it's picked
            document.querySelectorAll("#group .firstn-option").forEach(function (option) {
                option.hidden = positionSelect.value === "goalie";
            });
            if (positionSelect.value === "goalie" && group.value.startsWith("first")) {
                group.value = "";
            }
            document.getElementById("firstNDiv").hidden = !(typeSelect.value === "game" && group.value.startsWith("first"));
                
        },
        error: function (xhr, status, error) {
            console.error("Error:", error);
        },
    });
}
// Goal Times: the game filters plus period, goal type and time; no player stat filters or switches
const GOAL_TIMES_HIDDEN = ["positionDiv", "posDiv", "yrDiv", "numberDiv", "resultDiv", "gpDiv", "goalDiv", "assistsDiv",
                           "ptsDiv", "pensDiv", "pimDiv", "minsDiv", "gaDiv", "savesDiv", "streakDiv", "streakMinDiv"];
function showGoalTimesFilters() {
    const isGoalTimes = document.getElementById("type").value === "goaltimes";
    document.querySelectorAll(".goaltimes-stats").forEach(function (el) { el.hidden = !isGoalTimes; });
    // Stat Format: Individual (the goal list) plus the goal-time summaries
    document.querySelectorAll("#group option").forEach(function (option) {
        if (option.classList.contains("goaltimes-group")) {
            option.hidden = !isGoalTimes;
        } else if (option.value !== "") {
            option.hidden = isGoalTimes;
        }
    });
    document.querySelectorAll("#offcanvasPlayersFilters .form-switch:not(.goaltimes-stats)").forEach(function (el) { el.hidden = isGoalTimes; });
    document.getElementById("numberDiv").hidden = isGoalTimes;
    document.getElementById("yrDiv").hidden = isGoalTimes;
    if (!isGoalTimes) {
        return;
    }
    ["opponentDiv", "arenaDiv", "tourneyDiv", "locDiv", "dateDiv"].forEach(function (id) {
        const div = document.getElementById(id);
        div.classList.remove("hidden");
        div.querySelectorAll(".game-stats").forEach(function (el) { el.classList.remove("hidden"); });
    });
    GOAL_TIMES_HIDDEN.forEach(function (id) { document.getElementById(id).hidden = true; });
}

 function setSort(header) {
            var columnName = header.innerHTML;
            if(!columnName)
                return;
            var thElements = document.getElementsByTagName('th');
            document.getElementById("sortval").value = columnName.replace("<span class=\"arrow\">▲</span> ","").replace("<span class=\"arrow\">▼</span> ","")

            // Clear arrow from all other th elements
            for (var i = 0; i < thElements.length; i++) {
                var th = thElements[i];
                if (th !== header) {
                    var arrow = th.querySelector('.arrow');
                    if (arrow) {
                        th.removeChild(arrow);
                        th.innerHTML = th.innerHTML.trim();
                    }
                }
            }

            var arrow = header.querySelector('.arrow');
            if (arrow === null) {
                // Add up arrow
                arrow = document.createElement('span');
                arrow.className = 'arrow';
                arrow.innerHTML = '▼'; // Up arrow unicode

                header.appendChild(arrow);
                header.innerHTML += ' ';
                document.getElementById("isAscending").value = "true";
            } else if (arrow.innerHTML === '▼') {
                // Change to down arrow
                arrow.innerHTML = '▲'; // Down arrow unicode
                document.getElementById("isAscending").value = "false";
            } else {
                // Remove arrow
                header.removeChild(arrow);
                header.innerHTML = header.innerHTML.trim(); // Remove trailing space
                document.getElementById("isAscending").value = "";
            }
            submitForm();
}
