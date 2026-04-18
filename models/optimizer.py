# models/optimizer.py
import random
import math
from typing import List

class GeneticOptimizer:
    def __init__(self, demand_points: List[dict], candidates: List[dict],
                 budget: float, cost_per_station: float, max_stations: int, radius_km: float):
        self.demand_points = demand_points
        self.candidates = candidates
        self.budget = budget
        self.cost_per_station = cost_per_station
        self.max_stations = max_stations
        self.radius_km = radius_km

        self.coverage_map = self._build_coverage_map()
        self.pop_size = 50
        self.generations = 100
        self.mutation_rate = 0.1
        self.elite_size = 5

    def _build_coverage_map(self) -> List[List[int]]:
        coverage = []
        for cand in self.candidates:
            covered = []
            for j, d in enumerate(self.demand_points):
                dist = self._haversine(cand['lat'], cand['lng'], d['lat'], d['lng'])
                if dist <= self.radius_km:
                    covered.append(j)
            coverage.append(covered)
        return coverage

    @staticmethod
    def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        R = 6371
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lng2 - lng1)
        a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def _fitness(self, solution: List[int]) -> float:
        covered_indices = set()
        total_cost = 0
        for idx in solution:
            if idx >= len(self.candidates):
                continue
            total_cost += self.cost_per_station
            if total_cost > self.budget:
                return 0
            covered_indices.update(self.coverage_map[idx])
        total_demand = sum(d['demand'] for d in self.demand_points)
        if total_demand == 0:
            return 0
        covered_demand = sum(self.demand_points[i]['demand'] for i in covered_indices)
        return covered_demand / total_demand

    def _generate_individual(self) -> List[int]:
        num_stations = random.randint(1, self.max_stations)
        return random.sample(range(len(self.candidates)), min(num_stations, len(self.candidates)))

    def _crossover(self, parent1: List[int], parent2: List[int]) -> List[int]:
        if len(parent1) < 2 or len(parent2) < 2:
            return parent1[:]
        point = random.randint(1, min(len(parent1), len(parent2)) - 1)
        child = parent1[:point] + parent2[point:]
        child = list(set(child))
        return child[:self.max_stations]

    def _mutate(self, individual: List[int]) -> List[int]:
        if not individual or random.random() > self.mutation_rate:
            return individual
        mutated = individual[:]
        idx_to_replace = random.randint(0, len(mutated) - 1)
        new_gene = random.randint(0, len(self.candidates) - 1)
        mutated[idx_to_replace] = new_gene
        mutated = list(set(mutated))
        return mutated[:self.max_stations]

    def run(self):
        population = [self._generate_individual() for _ in range(self.pop_size)]
        best_solution = []
        best_fitness = 0.0
        convergence = []

        for gen in range(self.generations):
            fitness_scores = [self._fitness(ind) for ind in population]
            elite_indices = sorted(range(len(fitness_scores)), key=lambda i: fitness_scores[i], reverse=True)[:self.elite_size]
            elites = [population[i] for i in elite_indices]

            gen_best = max(fitness_scores)
            if gen_best > best_fitness:
                best_fitness = gen_best
                best_solution = population[fitness_scores.index(gen_best)][:]
            convergence.append(best_fitness)

            total_fitness = sum(fitness_scores)
            if total_fitness == 0:
                parents = random.choices(population, k=self.pop_size)
            else:
                probs = [f / total_fitness for f in fitness_scores]
                parents = random.choices(population, weights=probs, k=self.pop_size)

            next_pop = elites[:]
            while len(next_pop) < self.pop_size:
                p1, p2 = random.choices(parents, k=2)
                next_pop.append(self._crossover(p1, p2))
            population = [self._mutate(ind) for ind in next_pop]

        total_cost = len(best_solution) * self.cost_per_station
        return best_solution, best_fitness, convergence