$(document).ready(function() {
    // 키워드 검색 폼 처리
    $('#searchForm').submit(function(event) {
        event.preventDefault();
        var formData = $(this).serialize();

        $.ajax({
            type: "GET",
            url: $(this).attr('action'),
            data: formData,
            success: function(response) {
                // 검색 결과를 페이지에 동적으로 업데이트
                $('#searchResults').html(response);
            },
            error: function() {
                alert('Search failed!');
            }
        });
    });
});



function toggleNavbarMethod() {
    if ($(window).width() > 992) {
        $('.navbar .dropdown').hover(function () {
            $('.dropdown-toggle', this).trigger('click');
        }, function () {
            $('.dropdown-toggle', this).trigger('click').blur();
        });
    } else {
        $('.navbar .dropdown').off('mouseover').off('mouseout');
    }
}

function setupBackToTop() {
    $(window).scroll(function () {
        $('.back-to-top').toggle($(this).scrollTop() > 100);
    });

    $('.back-to-top').click(function () {
        $('html, body').animate({ scrollTop: 0 }, 1500, 'easeInOutExpo');
        return false;
    });
}

function setupCarousels() {
    $(".carousel-item").owlCarousel({
        autoplay: true,
        smartSpeed: 1500,
        margin: 30,
        dots: false,
        loop: true,
        nav: true,
        responsive: {
            0: { items: 1 },
            768: { items: 2 },
            992: { items: 3 },
            1200: { items: 4 }
        }
    });
}

function setupFormSubmit() {
    $('form').submit(function (event) {
        event.preventDefault();
        $.ajax({
            type: $(this).attr('method'),
            url: $(this).attr('action'),
            data: $(this).serialize(),
            success: function (data) {
                console.log(data);
                $('#result').html(data);
            },
            error: function (xhr, status, error) {
                console.error("Error: " + status + " " + error);
            }
        });
    });
}

function setupKeywordUpdate() {
    $('#yearCombo, #trendQuarter').change(function () {
        var year = $('#yearCombo').val();
        var quarter = $('#trendQuarter').val();
        fetchKeywords(`${year}-${quarter}`);
    });
}

function fetchKeywords(yearQuarter) {
    $.getJSON(`/api/keywords/${yearQuarter}`, function (data) {
        console.log('Keywords data:', data);
        updateUI(data);
    }).fail(function (jqXHR, textStatus, errorThrown) {
        console.error('Error fetching keywords:', textStatus, errorThrown);
    });
}

function updateUI(data) {
    // Update UI components based on fetched data
}

function goToSection(section) {
    const year = document.querySelector('select[name="year"]').value;
    const quarter = document.querySelector('select[name="quarter"]').value;
    window.location.href = `/trend_test_section?section=${section}&year=${year}&quarter=${quarter}`;
}

document.addEventListener('DOMContentLoaded', function() {
    var chatForm = document.getElementById('chat-form');

    function submitChatForm(event) {
        if (event) {
            event.preventDefault(); // 기본 제출 동작 방지
        }

        var messageInput = document.getElementById('textAreaExample');
        var userMessage = messageInput.value.trim();

        if (userMessage) {
            var chatBox = document.getElementById('chat-box');
            var userMessageElement = document.createElement('div');
            userMessageElement.classList.add('d-flex', 'flex-row', 'justify-content-end', 'mb-4');
            userMessageElement.innerHTML = `
                <div class="user-message">
                    <p class="small mb-0">${userMessage}</p>
                </div>
            `;
            chatBox.appendChild(userMessageElement);

            fetch('/chatbot', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                body: 'message=' + encodeURIComponent(userMessage)
            })
            .then(response => response.json())
            .then(data => {
                var botMessageElement = document.createElement('div');
                botMessageElement.classList.add('d-flex', 'flex-row', 'justify-content-start', 'mb-4');
                botMessageElement.innerHTML = `
                    <div class="bot-message">
                        <p class="small mb-0">${data.response}</p>
                    </div>
                `;
                chatBox.appendChild(botMessageElement);
                chatBox.scrollTop = chatBox.scrollHeight; // 스크롤을 맨 아래로 이동
            })
            .catch(error => {
                console.error('Error:', error);
            });

            messageInput.value = ''; // 입력 필드 초기화
        }
    }

    chatForm.addEventListener('submit', submitChatForm);

    // 엔터 키 이벤트에서 기본 제출 동작을 방지하고 아무 동작도 하지 않도록 설정
    document.getElementById('textAreaExample').addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault(); // 엔터 누를 때 기본 제출 동작 방지
        }
    });
});


function toggleChatPopup() {
        var popup = document.getElementById('chatbotPopup');
        popup.style.display = popup.style.display === 'none' ? 'block' : 'none';
    }

    document.getElementById('chatbot-icon').onclick = toggleChatPopup;

    document.addEventListener('DOMContentLoaded', function() {
        var chatForm = document.getElementById('chat-form');
        chatForm.addEventListener('submit', function(event) {
            event.preventDefault(); // 기본 제출 동작 방지

            var messageInput = document.getElementById('textAreaExample');
            var userMessage = messageInput.value.trim();

            if (userMessage) {
                var chatBox = document.getElementById('chat-box');
                var userMessageElement = document.createElement('div');
                userMessageElement.classList.add('user-message');
                userMessageElement.textContent = userMessage;
                chatBox.appendChild(userMessageElement);

                fetch('/chatbot', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded'
                    },
                    body: 'message=' + encodeURIComponent(userMessage)
                })
                .then(response => response.json())
                .then(data => {
                    var botMessageElement = document.createElement('div');
                    botMessageElement.classList.add('bot-message');
                    botMessageElement.textContent = data.response; // 'response' 키를 사용
                    chatBox.appendChild(botMessageElement);
                })
                .catch(error => {
                    console.error('Error:', error);
                });

                messageInput.value = ''; // 입력 필드 초기화
            }
        });

        // 엔터 키 이벤트 추가
        document.getElementById('textAreaExample').addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault(); // 엔터 누를 때 줄바꿈 방지
                chatForm.submit();
            }
        });
    });

// Fetch and display articles
function fetchArticles(category, count) {
    fetch(`/get_articles/${category}/${count}`)
        .then(response => response.json())
        .then(data => {
            const articlesContainer = document.getElementById('articles');
            articlesContainer.innerHTML = '';
            data.forEach(article => {
                const articleElement = document.createElement('div');
                articleElement.innerHTML = `<h3><a href="${article.link}" target="_blank">${article.title}</a></h3>`;
                articlesContainer.appendChild(articleElement);
            });
        });
}



