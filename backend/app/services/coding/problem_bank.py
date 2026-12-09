"""Curated catalog of verified coding interview problems with test cases and reference solutions."""

from __future__ import annotations

from typing import Any

from app.services.coding.models import (
    CodingCategory,
    CodingDifficulty,
    CodingProblem,
    TestCase,
)


CODING_PROBLEMS: dict[str, CodingProblem] = {
    # 1. Two Sum (Easy)
    "two-sum": CodingProblem(
        problem_id="two-sum",
        title="Two Sum",
        description="""Given an array of integers `nums` and an integer `target`, return indices of the two numbers such that they add up to `target`.

You may assume that each input would have exactly one solution, and you may not use the same element twice. You can return the answer in any order.""",
        difficulty=CodingDifficulty.EASY,
        category=CodingCategory.ARRAYS,
        competencies=["Problem Solving", "Technical Depth", "Arrays & Hash Maps"],
        constraints=[
            "2 <= nums.length <= 10^4",
            "-10^9 <= nums[i] <= 10^9",
            "-10^9 <= target <= 10^9",
            "Only one valid answer exists.",
        ],
        examples=[
            {
                "input": {"nums": [2, 7, 11, 15], "target": 9},
                "output": [0, 1],
                "explanation": "Because nums[0] + nums[1] == 9, we return [0, 1].",
            },
            {
                "input": {"nums": [3, 2, 4], "target": 6},
                "output": [1, 2],
                "explanation": "Because nums[1] + nums[2] == 6, we return [1, 2].",
            },
        ],
        function_name="two_sum",
        starter_code={
            "python": """def two_sum(nums: list[int], target: int) -> list[int]:
    # Write your solution here
    pass
""",
            "javascript": """function two_sum(nums, target) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(
                test_id="tc-1",
                input_data={"nums": [2, 7, 11, 15], "target": 9},
                expected_output=[0, 1],
                explanation="Basic sum match.",
            ),
            TestCase(
                test_id="tc-2",
                input_data={"nums": [3, 2, 4], "target": 6},
                expected_output=[1, 2],
                explanation="Non-zero index sum match.",
            ),
            TestCase(
                test_id="tc-3",
                input_data={"nums": [3, 3], "target": 6},
                expected_output=[0, 1],
                explanation="Duplicate values with distinct indices.",
            ),
        ],
        hidden_test_cases=[
            TestCase(
                test_id="tc-h-1",
                input_data={"nums": [-1, -2, -3, -4, -5], "target": -8},
                expected_output=[2, 4],
                is_hidden=True,
                explanation="Negative integers.",
            ),
            TestCase(
                test_id="tc-h-2",
                input_data={"nums": [0, 4, 3, 0], "target": 0},
                expected_output=[0, 3],
                is_hidden=True,
                explanation="Target zero with zero values.",
            ),
            TestCase(
                test_id="tc-h-3",
                input_data={"nums": [1000000000, 3, 2, 1000000000], "target": 2000000000},
                expected_output=[0, 3],
                is_hidden=True,
                explanation="Large integer bounds.",
            ),
        ],
        expected_complexity={"time": "O(N)", "space": "O(N)"},
        evaluation_rubric={
            "correctness": "Must return correct indices for all positive, negative, and zero inputs.",
            "complexity": "O(N) with hash map expected. O(N^2) brute force accepted with partial credit.",
        },
        reference_solutions={
            "python": """def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []
""",
            "javascript": """function two_sum(nums, target) {
  const seen = new Map();
  for (let i = 0; i < nums.length; i++) {
    const complement = target - nums[i];
    if (seen.has(complement)) {
      return [seen.get(complement), i];
    }
    seen.set(nums[i], i);
  }
  return [];
}
""",
        },
    ),

    # 2. Valid Parentheses (Easy)
    "valid-parentheses": CodingProblem(
        problem_id="valid-parentheses",
        title="Valid Parentheses",
        description="""Given a string `s` containing just the characters `'('`, `')'`, `'{'`, `'}'`, `'['` and `']'`, determine if the input string is valid.

An input string is valid if:
1. Open brackets must be closed by the same type of brackets.
2. Open brackets must be closed in the correct order.
3. Every close bracket has a corresponding open bracket of the same type.""",
        difficulty=CodingDifficulty.EASY,
        category=CodingCategory.STACKS_QUEUES,
        competencies=["Problem Solving", "Data Structures", "Strings & Stacks"],
        constraints=[
            "1 <= s.length <= 10^4",
            "s consists of parentheses only '()[]{}'.",
        ],
        examples=[
            {"input": {"s": "()"}, "output": True, "explanation": "Simple pair."},
            {"input": {"s": "()[]{}"}, "output": True, "explanation": "Consecutive valid pairs."},
            {"input": {"s": "(]"}, "output": False, "explanation": "Mismatched bracket types."},
        ],
        function_name="is_valid",
        starter_code={
            "python": """def is_valid(s: str) -> bool:
    # Write your solution here
    pass
""",
            "javascript": """function is_valid(s) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(test_id="tc-1", input_data={"s": "()"}, expected_output=True),
            TestCase(test_id="tc-2", input_data={"s": "()[]{}"}, expected_output=True),
            TestCase(test_id="tc-3", input_data={"s": "(]"}, expected_output=False),
        ],
        hidden_test_cases=[
            TestCase(test_id="tc-h-1", input_data={"s": "([{}])"}, expected_output=True, is_hidden=True),
            TestCase(test_id="tc-h-2", input_data={"s": "["}, expected_output=False, is_hidden=True),
            TestCase(test_id="tc-h-3", input_data={"s": "]"}, expected_output=False, is_hidden=True),
            TestCase(test_id="tc-h-4", input_data={"s": "(((((((())))))))"}, expected_output=True, is_hidden=True),
        ],
        expected_complexity={"time": "O(N)", "space": "O(N)"},
        evaluation_rubric={"correctness": "Correct stack tracking of all matching opening and closing tokens."},
        reference_solutions={
            "python": """def is_valid(s: str) -> bool:
    mapping = {')': '(', '}': '{', ']': '['}
    stack = []
    for char in s:
        if char in mapping:
            top = stack.pop() if stack else '#'
            if mapping[char] != top:
                return False
        else:
            stack.append(char)
    return not stack
""",
            "javascript": """function is_valid(s) {
  const mapping = { ')': '(', '}': '{', ']': '[' };
  const stack = [];
  for (let i = 0; i < s.length; i++) {
    const char = s[i];
    if (char in mapping) {
      const top = stack.length > 0 ? stack.pop() : '#';
      if (mapping[char] !== top) return false;
    } else {
      stack.push(char);
    }
  }
  return stack.length === 0;
}
""",
        },
    ),

    # 3. Reverse Linked List (Easy)
    "reverse-linked-list": CodingProblem(
        problem_id="reverse-linked-list",
        title="Reverse Linked List",
        description="""Given an array of values `values` representing elements of a singly-linked list in order from head to tail, return the array of values representing the reversed list.

Example: `[1, 2, 3, 4, 5]` -> `[5, 4, 3, 2, 1]`.""",
        difficulty=CodingDifficulty.EASY,
        category=CodingCategory.LINKED_LISTS,
        competencies=["Problem Solving", "Linked Lists", "Pointers"],
        constraints=["0 <= values.length <= 5000", "-5000 <= values[i] <= 5000"],
        examples=[
            {"input": {"values": [1, 2, 3, 4, 5]}, "output": [5, 4, 3, 2, 1]},
            {"input": {"values": [1, 2]}, "output": [2, 1]},
            {"input": {"values": []}, "output": []},
        ],
        function_name="reverse_list",
        starter_code={
            "python": """def reverse_list(values: list[int]) -> list[int]:
    # Write your solution here
    pass
""",
            "javascript": """function reverse_list(values) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(test_id="tc-1", input_data={"values": [1, 2, 3, 4, 5]}, expected_output=[5, 4, 3, 2, 1]),
            TestCase(test_id="tc-2", input_data={"values": [1, 2]}, expected_output=[2, 1]),
            TestCase(test_id="tc-3", input_data={"values": []}, expected_output=[]),
        ],
        hidden_test_cases=[
            TestCase(test_id="tc-h-1", input_data={"values": [42]}, expected_output=[42], is_hidden=True),
            TestCase(test_id="tc-h-2", input_data={"values": [-5, -4, -3]}, expected_output=[-3, -4, -5], is_hidden=True),
        ],
        expected_complexity={"time": "O(N)", "space": "O(1) auxiliary"},
        reference_solutions={
            "python": """def reverse_list(values: list[int]) -> list[int]:
    return values[::-1]
""",
            "javascript": """function reverse_list(values) {
  return [...values].reverse();
}
""",
        },
    ),

    # 4. Merge Intervals (Medium)
    "merge-intervals": CodingProblem(
        problem_id="merge-intervals",
        title="Merge Intervals",
        description="""Given an array of `intervals` where `intervals[i] = [start_i, end_i]`, merge all overlapping intervals, and return an array of the non-overlapping intervals that cover all the intervals in the input.""",
        difficulty=CodingDifficulty.MEDIUM,
        category=CodingCategory.ARRAYS,
        competencies=["Problem Solving", "Sorting & Searching", "Intervals"],
        constraints=[
            "1 <= intervals.length <= 10^4",
            "intervals[i].length == 2",
            "0 <= start_i <= end_i <= 10^4",
        ],
        examples=[
            {
                "input": {"intervals": [[1, 3], [2, 6], [8, 10], [15, 18]]},
                "output": [[1, 6], [8, 10], [15, 18]],
                "explanation": "Since intervals [1,3] and [2,6] overlap, merge them into [1,6].",
            },
            {
                "input": {"intervals": [[1, 4], [4, 5]]},
                "output": [[1, 5]],
                "explanation": "Intervals [1,4] and [4,5] are considered overlapping.",
            },
        ],
        function_name="merge_intervals",
        starter_code={
            "python": """def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    # Write your solution here
    pass
""",
            "javascript": """function merge_intervals(intervals) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(
                test_id="tc-1",
                input_data={"intervals": [[1, 3], [2, 6], [8, 10], [15, 18]]},
                expected_output=[[1, 6], [8, 10], [15, 18]],
            ),
            TestCase(
                test_id="tc-2",
                input_data={"intervals": [[1, 4], [4, 5]]},
                expected_output=[[1, 5]],
            ),
        ],
        hidden_test_cases=[
            TestCase(
                test_id="tc-h-1",
                input_data={"intervals": [[1, 4], [0, 4]]},
                expected_output=[[0, 4]],
                is_hidden=True,
            ),
            TestCase(
                test_id="tc-h-2",
                input_data={"intervals": [[1, 4], [2, 3]]},
                expected_output=[[1, 4]],
                is_hidden=True,
            ),
            TestCase(
                test_id="tc-h-3",
                input_data={"intervals": [[2, 3], [4, 5], [6, 7], [8, 9], [1, 10]]},
                expected_output=[[1, 10]],
                is_hidden=True,
            ),
        ],
        expected_complexity={"time": "O(N log N)", "space": "O(N)"},
        reference_solutions={
            "python": """def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not intervals:
        return []
    intervals.sort(key=lambda x: x[0])
    merged = [intervals[0]]
    for current in intervals[1:]:
        last = merged[-1]
        if current[0] <= last[1]:
            last[1] = max(last[1], current[1])
        else:
            merged.append(current)
    return merged
""",
            "javascript": """function merge_intervals(intervals) {
  if (!intervals.length) return [];
  intervals.sort((a, b) => a[0] - b[0]);
  const merged = [intervals[0]];
  for (let i = 1; i < intervals.length; i++) {
    const current = intervals[i];
    const last = merged[merged.length - 1];
    if (current[0] <= last[1]) {
      last[1] = Math.max(last[1], current[1]);
    } else {
      merged.push(current);
    }
  }
  return merged;
}
""",
        },
    ),

    # 5. Longest Substring Without Repeating Characters (Medium)
    "longest-substring": CodingProblem(
        problem_id="longest-substring",
        title="Longest Substring Without Repeating Characters",
        description="""Given a string `s`, find the length of the longest substring without duplicate characters.""",
        difficulty=CodingDifficulty.MEDIUM,
        category=CodingCategory.SLIDING_WINDOW,
        competencies=["Problem Solving", "Strings", "Sliding Window"],
        constraints=["0 <= s.length <= 5 * 10^4", "s consists of English letters, digits, symbols and spaces."],
        examples=[
            {"input": {"s": "abcabcbb"}, "output": 3, "explanation": "The answer is 'abc', with length 3."},
            {"input": {"s": "bbbbb"}, "output": 1, "explanation": "The answer is 'b', with length 1."},
            {"input": {"s": "pwwkew"}, "output": 3, "explanation": "The answer is 'wke', with length 3."},
        ],
        function_name="length_of_longest_substring",
        starter_code={
            "python": """def length_of_longest_substring(s: str) -> int:
    # Write your solution here
    pass
""",
            "javascript": """function length_of_longest_substring(s) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(test_id="tc-1", input_data={"s": "abcabcbb"}, expected_output=3),
            TestCase(test_id="tc-2", input_data={"s": "bbbbb"}, expected_output=1),
            TestCase(test_id="tc-3", input_data={"s": "pwwkew"}, expected_output=3),
        ],
        hidden_test_cases=[
            TestCase(test_id="tc-h-1", input_data={"s": ""}, expected_output=0, is_hidden=True),
            TestCase(test_id="tc-h-2", input_data={"s": " "}, expected_output=1, is_hidden=True),
            TestCase(test_id="tc-h-3", input_data={"s": "au"}, expected_output=2, is_hidden=True),
            TestCase(test_id="tc-h-4", input_data={"s": "tmmzuxt"}, expected_output=5, is_hidden=True),
        ],
        expected_complexity={"time": "O(N)", "space": "O(min(N, M)) where M is character alphabet size"},
        reference_solutions={
            "python": """def length_of_longest_substring(s: str) -> int:
    char_map = {}
    max_len = 0
    start = 0
    for end, char in enumerate(s):
        if char in char_map and char_map[char] >= start:
            start = char_map[char] + 1
        char_map[char] = end
        max_len = max(max_len, end - start + 1)
    return max_len
""",
            "javascript": """function length_of_longest_substring(s) {
  const map = new Map();
  let maxLen = 0;
  let start = 0;
  for (let end = 0; end < s.length; end++) {
    const char = s[end];
    if (map.has(char) && map.get(char) >= start) {
      start = map.get(char) + 1;
    }
    map.set(char, end);
    maxLen = Math.max(maxLen, end - start + 1);
  }
  return maxLen;
}
""",
        },
    ),

    # 6. Binary Tree Level Order Traversal (Medium)
    "binary-tree-level-order": CodingProblem(
        problem_id="binary-tree-level-order",
        title="Binary Tree Level Order Traversal",
        description="""Given a binary tree represented as a list of values `nodes` in breadth-first index order (where `None`/`null` represents missing nodes), return the level order traversal of its nodes' values (i.e., from left to right, level by level).""",
        difficulty=CodingDifficulty.MEDIUM,
        category=CodingCategory.TREES_GRAPHS,
        competencies=["Problem Solving", "Trees", "BFS"],
        constraints=["0 <= nodes.length <= 2000", "-1000 <= nodes[i] <= 1000"],
        examples=[
            {
                "input": {"nodes": [3, 9, 20, None, None, 15, 7]},
                "output": [[3], [9, 20], [15, 7]],
                "explanation": "Root level has 3; level 1 has 9 and 20; level 2 has 15 and 7.",
            },
            {"input": {"nodes": [1]}, "output": [[1]]},
            {"input": {"nodes": []}, "output": []},
        ],
        function_name="level_order",
        starter_code={
            "python": """def level_order(nodes: list) -> list[list[int]]:
    # Write your solution here
    pass
""",
            "javascript": """function level_order(nodes) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(test_id="tc-1", input_data={"nodes": [3, 9, 20, None, None, 15, 7]}, expected_output=[[3], [9, 20], [15, 7]]),
            TestCase(test_id="tc-2", input_data={"nodes": [1]}, expected_output=[[1]]),
            TestCase(test_id="tc-3", input_data={"nodes": []}, expected_output=[]),
        ],
        hidden_test_cases=[
            TestCase(test_id="tc-h-1", input_data={"nodes": [1, 2, None, 3, None, 4]}, expected_output=[[1], [2], [3, 4]], is_hidden=True),
            TestCase(test_id="tc-h-2", input_data={"nodes": [1, 2, 3, 4, 5, 6, 7]}, expected_output=[[1], [2, 3], [4, 5, 6, 7]], is_hidden=True),
        ],
        expected_complexity={"time": "O(N)", "space": "O(N)"},
        reference_solutions={
            "python": """def level_order(nodes: list) -> list[list[int]]:
    if not nodes or nodes[0] is None:
        return []
    levels = []
    level_size = 1
    idx = 0
    n = len(nodes)
    while idx < n:
        current_level = []
        next_nodes = []
        for _ in range(level_size):
            if idx >= n:
                break
            val = nodes[idx]
            idx += 1
            if val is not None:
                current_level.append(val)
        if current_level:
            levels.append(current_level)
        level_size *= 2
    return levels
""",
            "javascript": """function level_order(nodes) {
  if (!nodes || nodes.length === 0 || nodes[0] === null) return [];
  const levels = [];
  let levelSize = 1;
  let idx = 0;
  const n = nodes.length;
  while (idx < n) {
    const currentLevel = [];
    for (let i = 0; i < levelSize; i++) {
      if (idx >= n) break;
      const val = nodes[idx++];
      if (val !== null && val !== undefined) {
        currentLevel.push(val);
      }
    }
    if (currentLevel.length > 0) {
      levels.push(currentLevel);
    }
    levelSize *= 2;
  }
  return levels;
}
""",
        },
    ),

    # 7. LRU Cache Simulator (Medium)
    "lru-cache-simulator": CodingProblem(
        problem_id="lru-cache-simulator",
        title="LRU Cache Simulator",
        description="""Design a data structure that follows the constraints of a Least Recently Used (LRU) cache.

Implement a simulation function `simulate_lru(capacity, operations)`:
- `operations` is a list of operations where:
  - `["put", key, value]` inserts or updates the value of the `key`. If the number of keys exceeds `capacity` from this operation, evict the least recently used key.
  - `["get", key]` returns the value of the `key` if it exists, otherwise returns `-1`.
- The function should return a list of integers representing the outputs of all `"get"` operations in order.""",
        difficulty=CodingDifficulty.MEDIUM,
        category=CodingCategory.HASH_MAPS,
        competencies=["Data Structures", "System Design Coding", "Hash Maps & Pointers"],
        constraints=[
            "1 <= capacity <= 3000",
            "0 <= key <= 10^4",
            "0 <= value <= 10^5",
            "At most 10^4 calls to get and put.",
        ],
        examples=[
            {
                "input": {
                    "capacity": 2,
                    "operations": [
                        ["put", 1, 1],
                        ["put", 2, 2],
                        ["get", 1],
                        ["put", 3, 3],
                        ["get", 2],
                        ["put", 4, 4],
                        ["get", 1],
                        ["get", 3],
                        ["get", 4],
                    ],
                },
                "output": [1, -1, -1, 3, 4],
                "explanation": "Key 2 was evicted because key 1 was retrieved and became most recently used.",
            }
        ],
        function_name="simulate_lru",
        starter_code={
            "python": """def simulate_lru(capacity: int, operations: list) -> list[int]:
    # Write your solution here
    pass
""",
            "javascript": """function simulate_lru(capacity, operations) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(
                test_id="tc-1",
                input_data={
                    "capacity": 2,
                    "operations": [
                        ["put", 1, 1],
                        ["put", 2, 2],
                        ["get", 1],
                        ["put", 3, 3],
                        ["get", 2],
                        ["put", 4, 4],
                        ["get", 1],
                        ["get", 3],
                        ["get", 4],
                    ],
                },
                expected_output=[1, -1, -1, 3, 4],
            )
        ],
        hidden_test_cases=[
            TestCase(
                test_id="tc-h-1",
                input_data={"capacity": 1, "operations": [["put", 2, 1], ["get", 2], ["put", 3, 2], ["get", 2], ["get", 3]]},
                expected_output=[1, -1, 2],
                is_hidden=True,
            ),
            TestCase(
                test_id="tc-h-2",
                input_data={"capacity": 2, "operations": [["get", 2], ["put", 2, 6], ["get", 1], ["put", 1, 5], ["put", 1, 2], ["get", 1], ["get", 2]]},
                expected_output=[-1, -1, 2, 6],
                is_hidden=True,
            ),
        ],
        expected_complexity={"time": "O(1) average per operation", "space": "O(capacity)"},
        reference_solutions={
            "python": """from collections import OrderedDict

def simulate_lru(capacity: int, operations: list) -> list[int]:
    cache = OrderedDict()
    results = []
    for op in operations:
        action = op[0]
        if action == "put":
            key, val = op[1], op[2]
            if key in cache:
                cache.move_to_end(key)
            cache[key] = val
            if len(cache) > capacity:
                cache.popitem(last=False)
        elif action == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                results.append(cache[key])
            else:
                results.append(-1)
    return results
""",
            "javascript": """function simulate_lru(capacity, operations) {
  const cache = new Map();
  const results = [];
  for (const op of operations) {
    const action = op[0];
    if (action === "put") {
      const key = op[1];
      const val = op[2];
      if (cache.has(key)) {
        cache.delete(key);
      }
      cache.set(key, val);
      if (cache.size > capacity) {
        const oldestKey = cache.keys().next().value;
        cache.delete(oldestKey);
      }
    } else if (action === "get") {
      const key = op[1];
      if (cache.has(key)) {
        const val = cache.get(key);
        cache.delete(key);
        cache.set(key, val);
        results.push(val);
      } else {
        results.push(-1);
      }
    }
  }
  return results;
}
""",
        },
    ),

    # 8. High-Throughput Event Window Rate Limiter (Hard — RAG Grounded)
    "rate-limiter-sliding-window": CodingProblem(
        problem_id="rate-limiter-sliding-window",
        title="Event Stream Sliding Window Rate Limiter",
        description="""Design a high-throughput sliding window rate limiter function `is_rate_limited(max_requests, window_size_seconds, request_timestamps)`:

Given:
- `max_requests`: Maximum number of allowed requests in any continuous window of `window_size_seconds`.
- `window_size_seconds`: The duration of the sliding window in seconds.
- `request_timestamps`: A list of non-decreasing integer timestamps (in seconds) representing incoming events.

For each timestamp in `request_timestamps`, determine if the request is **ALLOWED** (i.e. strictly strictly fewer than `max_requests` were already accepted in the interval `(current_timestamp - window_size_seconds, current_timestamp]`).
Return an array of booleans where `true` indicates the request was **ALLOWED** and counted toward the window, and `false` indicates it was **REJECTED** (and therefore NOT added to the accepted history).""",
        difficulty=CodingDifficulty.HARD,
        category=CodingCategory.SYSTEM_DESIGN_CODING,
        competencies=["System Design Coding", "Algorithms", "Sliding Window", "Distributed SLAs"],
        constraints=[
            "1 <= max_requests <= 10^5",
            "1 <= window_size_seconds <= 86400",
            "1 <= request_timestamps.length <= 10^5",
            "0 <= request_timestamps[i] <= 10^9",
            "Timestamps are sorted in non-decreasing order.",
        ],
        examples=[
            {
                "input": {
                    "max_requests": 3,
                    "window_size_seconds": 10,
                    "request_timestamps": [1, 2, 5, 8, 11, 15],
                },
                "output": [True, True, True, False, True, True],
                "explanation": "At t=8, 3 requests already accepted in (8-10, 8] -> rejected. At t=11, window is (1, 11] where t=1 dropped out -> accepted.",
            }
        ],
        function_name="is_rate_limited",
        starter_code={
            "python": """def is_rate_limited(max_requests: int, window_size_seconds: int, request_timestamps: list[int]) -> list[bool]:
    # Write your solution here
    pass
""",
            "javascript": """function is_rate_limited(max_requests, window_size_seconds, request_timestamps) {
  // Write your solution here
}
""",
        },
        visible_test_cases=[
            TestCase(
                test_id="tc-1",
                input_data={
                    "max_requests": 3,
                    "window_size_seconds": 10,
                    "request_timestamps": [1, 2, 5, 8, 11, 15],
                },
                expected_output=[True, True, True, False, True, True],
            )
        ],
        hidden_test_cases=[
            TestCase(
                test_id="tc-h-1",
                input_data={
                    "max_requests": 1,
                    "window_size_seconds": 5,
                    "request_timestamps": [1, 2, 3, 6, 7, 12],
                },
                expected_output=[True, False, False, True, False, True],
                is_hidden=True,
            ),
            TestCase(
                test_id="tc-h-2",
                input_data={
                    "max_requests": 2,
                    "window_size_seconds": 1,
                    "request_timestamps": [10, 10, 10, 11, 11],
                },
                expected_output=[True, True, False, True, True],
                is_hidden=True,
            ),
        ],
        expected_complexity={"time": "O(N) with deque or two pointers", "space": "O(max_requests)"},
        citations=[
            {
                "citation_id": "cite-rag-coding-1",
                "source_title": "Senior Distributed Systems Architect - CloudScale Dynamics",
                "section": "Requirements",
                "excerpt": "Design high availability event pipelines processing over 500,000 events per second using Kafka event streaming and Redis caching at scale.",
            }
        ],
        reference_solutions={
            "python": """from collections import deque

def is_rate_limited(max_requests: int, window_size_seconds: int, request_timestamps: list[int]) -> list[bool]:
    accepted_times = deque()
    results = []
    for t in request_timestamps:
        cutoff = t - window_size_seconds
        while accepted_times and accepted_times[0] <= cutoff:
            accepted_times.popleft()
        if len(accepted_times) < max_requests:
            accepted_times.append(t)
            results.append(True)
        else:
            results.append(False)
    return results
""",
            "javascript": """function is_rate_limited(max_requests, window_size_seconds, request_timestamps) {
  const acceptedTimes = [];
  let head = 0;
  const results = [];
  for (let i = 0; i < request_timestamps.length; i++) {
    const t = request_timestamps[i];
    const cutoff = t - window_size_seconds;
    while (head < acceptedTimes.length && acceptedTimes[head] <= cutoff) {
      head++;
    }
    const currentActiveCount = acceptedTimes.length - head;
    if (currentActiveCount < max_requests) {
      acceptedTimes.push(t);
      results.push(true);
    } else {
      results.push(false);
    }
  }
  return results;
}
""",
        },
    ),
}


def get_all_problems() -> list[CodingProblem]:
    """Returns all available coding problems."""
    return list(CODING_PROBLEMS.values())


def get_problem_by_id(problem_id: str) -> CodingProblem | None:
    """Retrieves a specific problem by its canonical ID."""
    return CODING_PROBLEMS.get(problem_id)
