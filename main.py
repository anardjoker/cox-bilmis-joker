
import pygame
import json
import os
import random
import sys

pygame.init()

pygame.display.set_caption("ÇOX BİLMİŞ — BY JOKER")

WINDOW_SIZE = (1000, 700)
screen = pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)
clock = pygame.time.Clock()

BG = (17, 23, 39)
PANEL = (27, 36, 57)
CELL = (43, 56, 82)
ACTIVE = (65, 105, 160)
DONE = (39, 112, 91)
WHITE = (240, 244, 250)
MUTED = (165, 178, 198)
ACCENT = (91, 160, 245)
GOLD = (245, 195, 85)
RED = (205, 80, 80)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUESTION_FILE = os.path.join(BASE_DIR, "questions.json")

ALPHABET = list("ЙЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮЁ")
LEVELS_PER_CATEGORY = 30
WORDS_PER_LEVEL = 12


def font(size, bold=False):
    return pygame.font.SysFont("arial", size, bold=bold)


def text(surface, value, size, color, x, y, bold=False):
    image = font(size, bold).render(str(value), True, color)
    surface.blit(image, (x, y))


def wrap_text(value, selected_font, max_width):
    lines = []
    current = ""

    for word in value.split():
        test = (current + " " + word).strip()

        if selected_font.size(test)[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def clean_question_items(items):
    valid = []
    if not isinstance(items, list):
        return valid

    for item in items:
        if not isinstance(item, dict):
            continue
        answer = str(item.get("answer", "")).upper().replace("Ё", "Е")
        answer = "".join(c for c in answer if c.isalpha())
        clue = str(item.get("clue", "")).strip()
        if len(answer) >= 2 and clue:
            valid.append({"answer": answer, "clue": clue})
    return valid


def load_questions():
    try:
        with open(QUESTION_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        result = {}
        for category, category_data in data.items():
            # Köhnə JSON quruluşu: "Kateqoriya": [{answer, clue}, ...]
            if isinstance(category_data, list):
                items = clean_question_items(category_data)
                if items:
                    result[category] = {"legacy": items, "levels": []}
                continue

            # Yeni quruluş: "Kateqoriya": {"levels": [[...], [...]]}
            if isinstance(category_data, dict):
                raw_levels = category_data.get("levels", [])
                if isinstance(raw_levels, dict):
                    raw_levels = [raw_levels.get(str(i), []) for i in range(1, LEVELS_PER_CATEGORY + 1)]
                if isinstance(raw_levels, list):
                    levels = [clean_question_items(level) for level in raw_levels]
                    levels = [level for level in levels if level]
                    if levels:
                        result[category] = {"legacy": [], "levels": levels}
                        continue

                # Gələcəkdə birbaşa "1": [...], "2": [...] formatına da icazə ver.
                numbered = []
                for i in range(1, LEVELS_PER_CATEGORY + 1):
                    items = clean_question_items(category_data.get(str(i), []))
                    if items:
                        numbered.append(items)
                if numbered:
                    result[category] = {"legacy": [], "levels": numbered}

        return result
    except Exception as error:
        print("Ошибка чтения questions.json:", error)
        return {}


QUESTIONS = load_questions()


def make_crossword(items):
    """Mümkün qədər çox sözü kəsişdirərək krossvorda yerləşdirir."""
    words = []
    seen = set()

    for item in items:
        answer = str(item.get("answer", "")).upper()
        if answer and answer not in seen:
            seen.add(answer)
            words.append({"answer": answer, "clue": item.get("clue", "")})

    if not words:
        return {}, []

    # Uzun sözləri əvvəl saxlamaq adətən daha çox kəsişmə yaradır.
    words.sort(key=lambda item: len(item["answer"]), reverse=True)

    best_grid = {}
    best_placed = []
    attempts = min(160, max(40, len(words) * 12))

    for attempt in range(attempts):
        grid = {}
        placed = []

        # İlk söz hər cəhddə fərqli seçilə bilər.
        order = words[:]
        if attempt:
            random.shuffle(order)
            order.sort(key=lambda item: len(item["answer"]), reverse=True)

        first = order[0]
        first_answer = first["answer"]
        first_x = -(len(first_answer) // 2)

        for i, letter in enumerate(first_answer):
            grid[(first_x + i, 0)] = letter

        placed.append({
            "answer": first_answer,
            "clue": first["clue"],
            "x": first_x,
            "y": 0,
            "direction": "H",
            "solved": False
        })

        remaining = order[1:]
        random.shuffle(remaining)
        remaining.sort(key=lambda item: len(item["answer"]), reverse=True)

        for item in remaining:
            answer = item["answer"]
            candidates = []

            for old in placed:
                for old_index, old_letter in enumerate(old["answer"]):
                    for new_index, new_letter in enumerate(answer):
                        if old_letter != new_letter:
                            continue

                        if old["direction"] == "H":
                            x = old["x"] + old_index
                            y = old["y"] - new_index
                            direction = "V"
                        else:
                            x = old["x"] - new_index
                            y = old["y"] + old_index
                            direction = "H"

                        candidates.append((x, y, direction))

            random.shuffle(candidates)
            valid_candidates = []
            checked = set()

            for x, y, direction in candidates:
                candidate_key = (x, y, direction)
                if candidate_key in checked:
                    continue
                checked.add(candidate_key)

                positions = []
                for i in range(len(answer)):
                    if direction == "H":
                        positions.append((x + i, y))
                    else:
                        positions.append((x, y + i))

                position_set = set(positions)
                valid = True
                intersections = 0

                for i, pos in enumerate(positions):
                    if pos in grid:
                        if grid[pos] != answer[i]:
                            valid = False
                            break
                        intersections += 1
                    else:
                        if direction == "H":
                            side_cells = ((pos[0], pos[1] - 1), (pos[0], pos[1] + 1))
                        else:
                            side_cells = ((pos[0] - 1, pos[1]), (pos[0] + 1, pos[1]))

                        if any(cell in grid and cell not in position_set for cell in side_cells):
                            valid = False
                            break

                if not valid or intersections == 0:
                    continue

                if direction == "H":
                    before = (x - 1, y)
                    after = (x + len(answer), y)
                else:
                    before = (x, y - 1)
                    after = (x, y + len(answer))

                if before in grid or after in grid:
                    continue

                all_x = [cell[0] for cell in grid]
                all_y = [cell[1] for cell in grid]
                all_x.extend(pos[0] for pos in positions)
                all_y.extend(pos[1] for pos in positions)
                width = max(all_x) - min(all_x) + 1
                height = max(all_y) - min(all_y) + 1
                area = width * height

                # Daha çox kəsişmə və daha yığcam sahə üstün tutulur.
                score = area - intersections * 18 + random.random() * 3
                valid_candidates.append((score, x, y, direction, positions))

            if valid_candidates:
                valid_candidates.sort(key=lambda candidate: candidate[0])
                _, x, y, direction, positions = valid_candidates[0]

                for i, pos in enumerate(positions):
                    grid[pos] = answer[i]

                placed.append({
                    "answer": answer,
                    "clue": item["clue"],
                    "x": x,
                    "y": y,
                    "direction": direction,
                    "solved": False
                })

        if len(placed) > len(best_placed):
            best_grid = grid
            best_placed = placed

        if len(best_placed) == len(words):
            break

    print("Кроссворд: {} из {} слов".format(len(best_placed), len(words)))
    return best_grid, best_placed


class Game:

    def __init__(self):
        self.screen = screen
        self.state = "menu"
        self.category = None
        self.grid = {}
        self.words = []
        self.selected_word = None
        self.cursor = 0
        self.user_letters = {}
        self.fullscreen = False
        self.scroll = 0
        self.message = ""
        self.message_color = GOLD
        self.message_time = 0
        self.cell_rects = []
        self.key_rects = []
        self.delete_rect = None
        self.next_level_rect = None
        self.grid_origin = (0, 0)
        self.cell_size = 30
        self.grid_min = (0, 0)

        self.help_rects = {}
        self.choice_options = None
        self.choice_rects = []
        self.confirm_exit = False
        self.exit_yes_rect = pygame.Rect(0, 0, 0, 0)
        self.exit_no_rect = pygame.Rect(0, 0, 0, 0)

        self.current_level = 1
        self.level_complete = False
        self.completion_popup = None
        self.complete_yes_rect = pygame.Rect(0, 0, 0, 0)
        self.complete_no_rect = pygame.Rect(0, 0, 0, 0)

    def notify(self, message, color=GOLD):
        self.message = message
        self.message_color = color
        self.message_time = pygame.time.get_ticks()

    def get_level_items(self, category, level):
        category_data = QUESTIONS[category]
        levels = category_data.get("levels", [])

        if levels:
            if level <= len(levels):
                return levels[level - 1]
            return []

        # JSON yenilənənədək köhnə sual siyahısından hər səviyyə üçün
        # təsadüfi sözlər seçilir. Bu müvəqqəti uyğunluqdur.
        pool = category_data.get("legacy", [])
        if not pool:
            return []
        count = min(WORDS_PER_LEVEL, len(pool))
        return random.sample(pool, count)

    def start_category(self, category, level=1):
        self.category = category
        self.current_level = level
        items = self.get_level_items(category, level)
        self.grid, self.words = make_crossword(items)
        self.user_letters = {}
        self.selected_word = None
        self.cursor = 0
        self.scroll = 0
        self.choice_options = None
        self.level_complete = False
        self.completion_popup = None

        if self.words:
            self.select_word(0)
        else:
            self.notify("Для этого уровня пока нет вопросов", RED)

        self.state = "game"

    def finish_level(self):
        if self.level_complete:
            return
        self.level_complete = True
        if self.current_level >= LEVELS_PER_CATEGORY:
            self.completion_popup = "category"
        else:
            self.completion_popup = "level"

    def go_to_next_level(self):
        """Manually skip the current level without marking it completed."""
        if self.current_level < LEVELS_PER_CATEGORY:
            next_level = self.current_level + 1
            if not self.get_level_items(self.category, next_level):
                self.notify("Следующий уровень пока не добавлен", RED)
                return
            self.start_category(self.category, next_level)
            return

        categories = list(QUESTIONS.keys())
        try:
            current_index = categories.index(self.category)
        except ValueError:
            self.notify("Не удалось определить следующую категорию", RED)
            return

        if current_index + 1 < len(categories):
            next_category = categories[current_index + 1]
            if not self.get_level_items(next_category, 1):
                self.notify("Следующая категория пока не готова", RED)
                return
            self.start_category(next_category, 1)
        else:
            self.state = "categories"
            self.notify("Все категории пройдены!", GOLD)

    def word_positions(self, word):
        result = []

        for i in range(len(word["answer"])):
            if word["direction"] == "H":
                result.append((word["x"] + i, word["y"]))
            else:
                result.append((word["x"], word["y"] + i))

        return result

    def select_word(self, index):
        if 0 <= index < len(self.words):
            self.selected_word = index
            self.cursor = 0

            word = self.words[index]
            positions = self.word_positions(word)

            for i, pos in enumerate(positions):
                if pos not in self.user_letters:
                    self.cursor = i
                    break

    def active_word(self):
        if self.selected_word is None:
            return None

        return self.words[self.selected_word]

    def select_cell(self, pos):
        matches = []

        for i, word in enumerate(self.words):
            if pos in self.word_positions(word) and not word["solved"]:
                matches.append(i)

        if not matches:
            return

        if self.selected_word in matches:
            index = (matches.index(self.selected_word) + 1) % len(matches)
            self.select_word(matches[index])
        else:
            self.select_word(matches[0])

        word = self.active_word()
        positions = self.word_positions(word)

        if pos in positions:
            self.cursor = positions.index(pos)

    def write_letter(self, letter):
        word = self.active_word()

        if not word or word["solved"]:
            return

        positions = self.word_positions(word)

        while self.cursor < len(positions):
            if positions[self.cursor] not in self.user_letters:
                break
            self.cursor += 1

        if self.cursor >= len(positions):
            return

        self.user_letters[positions[self.cursor]] = letter
        self.cursor += 1

        if self.cursor >= len(positions):
            self.check_word()

    def delete_letter(self):
        word = self.active_word()

        if not word or word["solved"]:
            return

        positions = self.word_positions(word)

        if self.cursor > 0:
            self.cursor -= 1

        self.user_letters.pop(positions[self.cursor], None)

    def check_word(self):
        word = self.active_word()

        if not word:
            return

        positions = self.word_positions(word)

        typed = "".join(
            self.user_letters.get(pos, "")
            for pos in positions
        )

        if typed == word["answer"]:
            word["solved"] = True
            self.notify("Правильно!", (80, 220, 150))

            for i, other in enumerate(self.words):
                if not other["solved"]:
                    self.select_word(i)
                    return

            self.notify("Кроссворд решён!", GOLD)
            self.finish_level()

        else:
            self.notify("Попробуйте ещё раз", RED)

    # ---------------- КОМАНДЫ ПОМОЩИ ----------------

    def next_empty_index(self, word):
        if not word:
            return None

        positions = self.word_positions(word)

        for i, pos in enumerate(positions):
            if pos not in self.user_letters:
                return i

        return None

    def help_open_letter(self):
        word = self.active_word()

        if not word or word["solved"]:
            self.notify("Сначала выберите нерешённое слово", RED)
            return

        index = self.next_empty_index(word)

        if index is None:
            self.check_word()
            return

        pos = self.word_positions(word)[index]
        self.user_letters[pos] = word["answer"][index]

        next_index = self.next_empty_index(word)

        if next_index is not None:
            self.cursor = next_index

        self.notify("Открыта одна буква", (80, 220, 150))

        if self.next_empty_index(word) is None:
            self.check_word()

    def help_three_choices(self):
        word = self.active_word()

        if not word or word["solved"]:
            self.notify("Сначала выберите нерешённое слово", RED)
            return

        index = self.next_empty_index(word)

        if index is None:
            self.check_word()
            return

        correct = word["answer"][index]
        wrong = [letter for letter in ALPHABET if letter != correct]

        options = [correct] + random.sample(wrong, 2)
        random.shuffle(options)

        self.choice_options = (options, correct, index)

    def help_open_word(self):
        word = self.active_word()

        if not word:
            self.notify("Сначала выберите слово", RED)
            return

        positions = self.word_positions(word)

        for i, pos in enumerate(positions):
            self.user_letters[pos] = word["answer"][i]

        self.cursor = len(positions)
        self.choice_options = None

        self.notify("Слово открыто", (80, 220, 150))
        self.check_word()

    # ---------------- ОКНО ТРЁХ ВАРИАНТОВ ----------------

    def draw_choice_popup(self):
        if not self.choice_options:
            return

        s = self.screen
        w, h = s.get_size()

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        s.blit(overlay, (0, 0))

        box = pygame.Rect(w // 2 - 190, h // 2 - 105, 380, 210)

        pygame.draw.rect(s, PANEL, box, border_radius=16)
        pygame.draw.rect(s, ACCENT, box, 2, border_radius=16)

        title = font(22, True).render(
            "Выберите одну из 3 букв", True, WHITE
        )

        s.blit(title, title.get_rect(center=(w // 2, box.y + 45)))

        options, correct, index = self.choice_options

        self.choice_rects = []

        for i, letter in enumerate(options):
            rect = pygame.Rect(
                box.x + 30 + i * 112,
                box.y + 95,
                88,
                70
            )

            pygame.draw.rect(s, CELL, rect, border_radius=10)
            pygame.draw.rect(s, ACCENT, rect, 2, border_radius=10)

            rendered = font(30, True).render(letter, True, WHITE)

            s.blit(
                rendered,
                rendered.get_rect(center=rect.center)
            )

            self.choice_rects.append(rect)

        hint = font(14).render(
            "Одна буква подходит к слову", True, MUTED
        )

        s.blit(
            hint,
            hint.get_rect(center=(w // 2, box.y + 180))
        )

    # ---------------- ОКНО ЗАВЕРШЕНИЯ УРОВНЯ ----------------

    def draw_completion_popup(self):
        if not self.completion_popup:
            return

        s = self.screen
        w, h = s.get_size()
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        s.blit(overlay, (0, 0))

        box = pygame.Rect(w // 2 - 245, h // 2 - 105, 490, 210)
        pygame.draw.rect(s, PANEL, box, border_radius=16)
        pygame.draw.rect(s, ACCENT, box, 2, border_radius=16)

        if self.completion_popup == "category":
            title_text = "Категория завершена!"
            question_text = "Перейти к следующей категории?"
        else:
            title_text = "Уровень завершён!"
            question_text = "Перейти к следующему уровню?"

        title = font(24, True).render(title_text, True, WHITE)
        question = font(18).render(question_text, True, MUTED)
        s.blit(title, title.get_rect(center=(w // 2, box.y + 55)))
        s.blit(question, question.get_rect(center=(w // 2, box.y + 100)))

        self.complete_yes_rect = pygame.Rect(w // 2 - 145, box.y + 140, 125, 45)
        self.complete_no_rect = pygame.Rect(w // 2 + 20, box.y + 140, 125, 45)
        pygame.draw.rect(s, ACCENT, self.complete_yes_rect, border_radius=8)
        pygame.draw.rect(s, CELL, self.complete_no_rect, border_radius=8)
        yes = font(18, True).render("Да", True, WHITE)
        no = font(18, True).render("Нет", True, WHITE)
        s.blit(yes, yes.get_rect(center=self.complete_yes_rect.center))
        s.blit(no, no.get_rect(center=self.complete_no_rect.center))

    def advance_after_completion(self, accepted):
        popup = self.completion_popup
        self.completion_popup = None

        if not accepted:
            return

        if popup == "level":
            self.start_category(self.category, self.current_level + 1)
            return

        if popup == "category":
            categories = list(QUESTIONS.keys())
            current_index = categories.index(self.category)
            if current_index + 1 < len(categories):
                self.start_category(categories[current_index + 1], 1)
            else:
                self.state = "categories"
                self.notify("Вы прошли все категории!", GOLD)

    # ---------------- ОКНО ВЫХОДА ----------------

    def draw_exit_popup(self):
        if not self.confirm_exit:
            return

        s = self.screen
        w, h = s.get_size()

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        s.blit(overlay, (0, 0))

        box = pygame.Rect(
            w // 2 - 230,
            h // 2 - 90,
            460,
            180
        )

        pygame.draw.rect(s, PANEL, box, border_radius=16)
        pygame.draw.rect(s, ACCENT, box, 2, border_radius=16)

        title = font(21, True).render(
            "Вы действительно хотите выйти из игры?",
            True,
            WHITE
        )

        s.blit(
            title,
            title.get_rect(center=(w // 2, box.y + 55))
        )

        self.exit_yes_rect = pygame.Rect(
            w // 2 - 145,
            box.y + 105,
            125,
            45
        )

        self.exit_no_rect = pygame.Rect(
            w // 2 + 20,
            box.y + 105,
            125,
            45
        )

        pygame.draw.rect(s, RED, self.exit_yes_rect, border_radius=8)
        pygame.draw.rect(s, ACCENT, self.exit_no_rect, border_radius=8)

        yes = font(18, True).render("Да", True, WHITE)
        no = font(18, True).render("Нет", True, WHITE)

        s.blit(yes, yes.get_rect(center=self.exit_yes_rect.center))
        s.blit(no, no.get_rect(center=self.exit_no_rect.center))

    # ---------------- КЛАВИАТУРА ----------------

    def draw_keyboard(self):
        s = self.screen
        w, h = s.get_size()

        panel_y = h - 165

        pygame.draw.rect(
            s,
            PANEL,
            (10, panel_y, w - 20, 155),
            border_radius=14
        )

        text(s, "Клавиатура", 16, MUTED, 25, panel_y + 7, True)

        self.key_rects = []

        key_w = max(20, min(55, (w - 80) // 11))
        key_h = 30
        gap = 4

        rows = [
            ALPHABET[0:11],
            ALPHABET[11:22],
            ALPHABET[22:33]
        ]

        for row_index, letters in enumerate(rows):
            total_w = (
                len(letters) * key_w
                + (len(letters) - 1) * gap
            )

            start_x = (w - total_w) // 2
            y = panel_y + 30 + row_index * 34

            for col, letter in enumerate(letters):
                x = start_x + col * (key_w + gap)

                rect = pygame.Rect(
                    x, y, key_w, key_h
                )

                pygame.draw.rect(
                    s, CELL, rect,
                    border_radius=6
                )

                pygame.draw.rect(
                    s, (75, 92, 125), rect, 1,
                    border_radius=6
                )

                rendered = font(17, True).render(
                    letter, True, WHITE
                )

                s.blit(
                    rendered,
                    rendered.get_rect(center=rect.center)
                )

                self.key_rects.append((rect, letter))

        self.delete_rect = pygame.Rect(25, h - 28, 105, 23)

        pygame.draw.rect(
            s, RED, self.delete_rect,
            border_radius=5
        )

        text(s, "Удалить", 13, WHITE, 42, h - 26, True)

        # Üç kömək düyməsi və növbəti səviyyəyə keçid
        help_y = h - 28
        next_width = min(190, max(140, w // 5))
        self.next_level_rect = pygame.Rect(
            w - next_width - 20, help_y, next_width, 23
        )
        pygame.draw.rect(s, ACCENT, self.next_level_rect, border_radius=5)
        next_font_size = 10 if next_width < 165 else 12
        next_label = font(next_font_size, True).render(
            "Следующий уровень", True, WHITE
        )
        s.blit(next_label, next_label.get_rect(center=self.next_level_rect.center))

        help_start = 145
        help_gap = 7
        help_available = max(180, self.next_level_rect.x - help_start - 12)
        help_width = max(55, min(130, (help_available - 2 * help_gap) // 3))

        help_specs = [
            ("letter", "Буква"),
            ("three", "3 варианта"),
            ("word", "Слово")
        ]

        self.help_rects = {}

        for i, (key, label) in enumerate(help_specs):
            rect = pygame.Rect(
                help_start + i * (help_width + help_gap),
                help_y,
                help_width,
                23
            )

            self.help_rects[key] = rect

            pygame.draw.rect(
                s, (55, 82, 120), rect,
                border_radius=5
            )

            text(
                s, label, 11 if help_width < 90 else 12, WHITE,
                rect.x + 4, rect.y + 4, True
            )

    # ---------------- OYUN EKRANI ----------------

    def draw_game(self):
        s = self.screen
        w, h = s.get_size()

        s.fill(BG)

        text(s, self.category, 23, WHITE, 15, 10, True)
        text(s, f"Уровень {self.current_level} / {LEVELS_PER_CATEGORY}", 15, GOLD, 17, 42)
        text(s, "ESC — главное меню", 13, MUTED, 17, 62)

        if not self.grid:
            text(
                s,
                "Не удалось создать кроссворд",
                22,
                GOLD,
                30,
                120
            )
            return

        min_x = min(x for x, y in self.grid)
        max_x = max(x for x, y in self.grid)
        min_y = min(y for x, y in self.grid)
        max_y = max(y for x, y in self.grid)

        grid_w = max_x - min_x + 1
        grid_h = max_y - min_y + 1

        right_x = int(w * 0.63)

        available_w = right_x - 30
        available_h = h - 205

        cell = min(
            38,
            available_w // max(1, grid_w),
            available_h // max(1, grid_h)
        )

        cell = max(8, cell)

        origin_x = max(
            10,
            (available_w - grid_w * cell) // 2 + 10
        )

        origin_y = max(
            65,
            (available_h - grid_h * cell) // 2 + 65
        )

        self.cell_size = cell
        self.grid_origin = (origin_x, origin_y)
        self.grid_min = (min_x, min_y)
        self.cell_rects = []

        active = self.active_word()

        active_positions = set(
            self.word_positions(active)
        ) if active else set()

        for pos, letter in self.grid.items():
            gx, gy = pos

            x = origin_x + (gx - min_x) * cell
            y = origin_y + (gy - min_y) * cell

            rect = pygame.Rect(
                x, y, max(2, cell - 2), max(2, cell - 2)
            )

            self.cell_rects.append((rect, pos))

            color = CELL

            if pos in active_positions:
                color = ACTIVE

            if all(
                word["solved"]
                for word in self.words
                if pos in self.word_positions(word)
            ):
                color = DONE

            pygame.draw.rect(
                s, color, rect,
                border_radius=3
            )

            value = self.user_letters.get(pos, "")

            if value:
                rendered = font(
                    max(10, cell // 2), True
                ).render(value, True, WHITE)

                s.blit(
                    rendered,
                    rendered.get_rect(center=rect.center)
                )

            if active and pos in active_positions:
                positions = self.word_positions(active)

                if (
                    0 <= self.cursor < len(positions)
                    and positions[self.cursor] == pos
                ):
                    pygame.draw.rect(
                        s, GOLD, rect, 2,
                        border_radius=3
                    )

        panel = pygame.Rect(
            right_x,
            70,
            max(100, w - right_x - 15),
            max(100, h - 275)
        )

        pygame.draw.rect(
            s, PANEL, panel,
            border_radius=12
        )

        text(
            s,
            "По горизонтали",
            16,
            GOLD,
            right_x + 10,
            82,
            True
        )

        y = 110
        clue_font = font(12)
        max_width = max(80, w - right_x - 40)

        for i, word in enumerate(self.words):
            if word["direction"] != "H":
                continue

            marker = "✓ " if word["solved"] else ""
            prefix = marker + word["clue"]

            if i == self.selected_word:
                color = ACCENT
            elif word["solved"]:
                color = (100, 205, 155)
            else:
                color = WHITE

            lines = wrap_text(prefix, clue_font, max_width)

            for line in lines:
                if y < h - 205:
                    text(
                        s, line, 12, color,
                        right_x + 10, y
                    )
                y += 14

            y += 2

        y += 5

        if y < h - 185:
            text(
                s,
                "По вертикали",
                16,
                GOLD,
                right_x + 10,
                y,
                True
            )

        y += 27

        for i, word in enumerate(self.words):
            if word["direction"] != "V":
                continue

            marker = "✓ " if word["solved"] else ""
            prefix = marker + word["clue"]

            if i == self.selected_word:
                color = ACCENT
            elif word["solved"]:
                color = (100, 205, 155)
            else:
                color = WHITE

            lines = wrap_text(prefix, clue_font, max_width)

            for line in lines:
                if y < h - 200:
                    text(
                        s, line, 12, color,
                        right_x + 10, y
                    )
                y += 14

            y += 2

        self.draw_keyboard()

        if self.message:
            text(
                s,
                self.message,
                16,
                self.message_color,
                20,
                h - 195,
                True
            )

    # ---------------- EKRANLAR ----------------

    def draw_menu(self):
        s = self.screen
        w, h = s.get_size()
        s.fill(BG)

        title_size = min(52, max(30, w // 18))

        text(s, "ÇOX BİLMİŞ", title_size, WHITE, 65, 80, True)
        text(s, "BY JOKER", 18, GOLD, 70, 137, True)
        text(s, "Игра для любознательных", 23, MUTED, 70, 165)

        panel_rect = pygame.Rect(
            40, 210,
            max(200, w - 80),
            min(300, h - 250)
        )

        pygame.draw.rect(
            s, PANEL, panel_rect,
            border_radius=20
        )

        text(s, "Добро пожаловать!", 30, WHITE, 75, 255, True)

        text(
            s,
            "Проверьте свои знания в классическом кроссворде.",
            18,
            MUTED,
            78,
            325
        )

        button = pygame.Rect(78, 400, 230, 55)

        pygame.draw.rect(
            s, ACCENT, button,
            border_radius=12
        )

        text(s, "Начать игру", 23, WHITE, 125, 414, True)

        text(
            s,
            "F11 — полный экран",
            16,
            MUTED,
            40,
            h - 30
        )

    def draw_categories(self):
        s = self.screen
        w, h = s.get_size()
        s.fill(BG)

        text(s, "Выберите категорию", 30, WHITE, 30, 25, True)
        text(s, "ESC — выход", 16, MUTED, 30, h - 30)

        categories = list(QUESTIONS.keys())

        card_w = max(150, (w - 100) // 2)
        card_h = 50
        gap_y = 10
        start_y = 85

        visible_rows = max(1, (h - 145) // (card_h + gap_y))

        max_scroll = max(
            0,
            (len(categories) + 1) // 2 - visible_rows
        )

        self.scroll = max(0, min(self.scroll, max_scroll))

        for i, category in enumerate(categories):
            row = i // 2 - self.scroll
            col = i % 2

            if row < 0 or row >= visible_rows:
                continue

            x = 30 + col * (card_w + 20)
            y = start_y + row * (card_h + gap_y)

            rect = pygame.Rect(x, y, card_w, card_h)

            pygame.draw.rect(
                s, PANEL, rect,
                border_radius=10
            )

            pygame.draw.rect(
                s, CELL, rect, 1,
                border_radius=10
            )

            text(s, category, 17, WHITE, x + 12, y + 15)

    def draw(self):
        if self.state == "menu":
            self.draw_menu()

        elif self.state == "categories":
            self.draw_categories()

        elif self.state == "game":
            self.draw_game()

        self.draw_choice_popup()
        self.draw_completion_popup()
        self.draw_exit_popup()

        pygame.display.flip()

    # ---------------- DÜYMƏLƏR ----------------

    def handle_click(self, pos):

        if self.confirm_exit:
            if self.exit_yes_rect.collidepoint(pos):
                pygame.quit()
                sys.exit()

            if self.exit_no_rect.collidepoint(pos):
                self.confirm_exit = False

            return

        if self.completion_popup:
            if self.complete_yes_rect.collidepoint(pos):
                self.advance_after_completion(True)
            elif self.complete_no_rect.collidepoint(pos):
                self.advance_after_completion(False)
            return

        if self.choice_options:
            for i, rect in enumerate(self.choice_rects):
                if rect.collidepoint(pos):
                    options, correct, index = self.choice_options
                    chosen = options[i]

                    self.choice_options = None

                    if chosen == correct:
                        word = self.active_word()

                        if word and not word["solved"]:
                            pos_to_fill = self.word_positions(word)[index]
                            self.user_letters[pos_to_fill] = chosen

                            next_index = self.next_empty_index(word)

                            if next_index is not None:
                                self.cursor = next_index

                            self.notify(
                                "Верно! Буква открыта",
                                (80, 220, 150)
                            )

                            if self.next_empty_index(word) is None:
                                self.check_word()
                    else:
                        self.notify(
                            "Неверный вариант. Попробуйте снова",
                            RED
                        )

                    return

            return

        if self.state == "menu":
            if pygame.Rect(78, 400, 230, 55).collidepoint(pos):
                self.state = "categories"

            return

        if self.state == "categories":
            w, h = self.screen.get_size()

            categories = list(QUESTIONS.keys())

            card_w = max(150, (w - 100) // 2)
            card_h = 50
            gap_y = 10

            visible_rows = max(
                1,
                (h - 145) // (card_h + gap_y)
            )

            for i, category in enumerate(categories):
                row = i // 2 - self.scroll
                col = i % 2

                if row < 0 or row >= visible_rows:
                    continue

                x = 30 + col * (card_w + 20)
                y = 85 + row * (card_h + gap_y)

                if pygame.Rect(
                    x, y, card_w, card_h
                ).collidepoint(pos):
                    self.start_category(category)
                    return

        elif self.state == "game":

            # Kömək düymələri
            for key, rect in self.help_rects.items():
                if rect.collidepoint(pos):

                    if key == "letter":
                        self.help_open_letter()

                    elif key == "three":
                        self.help_three_choices()

                    elif key == "word":
                        self.help_open_word()

                    return

            for rect, cell_pos in self.cell_rects:
                if rect.collidepoint(pos):
                    self.select_cell(cell_pos)
                    return

            for rect, letter in self.key_rects:
                if rect.collidepoint(pos):
                    self.write_letter(letter)
                    return

            if (
                self.delete_rect
                and self.delete_rect.collidepoint(pos)
            ):
                self.delete_letter()
                return

            if (
                self.next_level_rect
                and self.next_level_rect.collidepoint(pos)
            ):
                self.go_to_next_level()
                return

    # ---------------- KLAVİATURA İDARƏSİ ----------------

    def handle_key(self, event):

        if self.confirm_exit:
            if event.key in (pygame.K_y, pygame.K_RETURN):
                pygame.quit()
                sys.exit()

            if event.key in (pygame.K_n, pygame.K_ESCAPE):
                self.confirm_exit = False

            return

        if self.choice_options and event.key == pygame.K_ESCAPE:
            self.choice_options = None
            return

        if self.completion_popup:
            if event.key == pygame.K_ESCAPE:
                self.completion_popup = None
            return

        if event.key == pygame.K_ESCAPE:
            if self.state == "game":
                self.choice_options = None
                self.completion_popup = None
                self.state = "menu"
            elif self.state == "categories":
                self.state = "menu"
            elif self.state == "menu":
                self.confirm_exit = True
            return

        if event.key == pygame.K_F11:
            self.toggle_fullscreen()
            return

        if self.state != "game":
            return

        if event.key == pygame.K_TAB and self.words:
            self.select_word(
                (self.selected_word + 1) % len(self.words)
            )


    # ---------------- TAM EKRAN ----------------

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen

        if self.fullscreen:
            self.screen = pygame.display.set_mode(
                (0, 0),
                pygame.FULLSCREEN
            )
        else:
            self.screen = pygame.display.set_mode(
                WINDOW_SIZE,
                pygame.RESIZABLE
            )

        pygame.display.set_caption("ÇOX BİLMİŞ — BY JOKER")

    # ---------------- ƏSAS DÖVR ----------------

    def run(self):
        if not QUESTIONS:
            print("questions.json faylı oxunmadı.")
            return

        running = True

        while running:
            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    running = False

                elif (
                    event.type == pygame.VIDEORESIZE
                    and not self.fullscreen
                ):
                    new_w = max(700, event.w)
                    new_h = max(500, event.h)

                    self.screen = pygame.display.set_mode(
                        (new_w, new_h),
                        pygame.RESIZABLE
                    )

                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event)

                    if (
                        self.state == "categories"
                        and not self.confirm_exit
                    ):
                        if event.key == pygame.K_DOWN:
                            self.scroll += 1

                        elif event.key == pygame.K_UP:
                            self.scroll = max(0, self.scroll - 1)

                elif event.type == pygame.MOUSEBUTTONDOWN:

                    if event.button == 1:
                        self.handle_click(event.pos)

                    elif (
                        event.button == 4
                        and self.state == "categories"
                    ):
                        self.scroll = max(0, self.scroll - 1)

                    elif (
                        event.button == 5
                        and self.state == "categories"
                    ):
                        self.scroll += 1

            self.draw()
            clock.tick(60)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
