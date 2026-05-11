"""
Dynamic Routing Network Simulator (Distance Vector)
This script simulates routers exchanging routing tables to find the shortest
paths, and dynamically updating when a network link breaks or changes cost.
"""

class Router:
    def __init__(self, name):
        self.name = name
        # Routing table format -> destination: {'cost': int, 'next_hop': str}
        # A router knows the distance to itself is 0.
        self.routing_table = {name: {'cost': 0, 'next_hop': name}}
        self.neighbors = {}  # neighbor_name: link_cost
        self.inbox = []      # Queue to hold incoming distance vectors from neighbors

    def update_neighbor(self, neighbor_name, cost):
        """Adds or updates a direct link to a neighbor."""
        self.neighbors[neighbor_name] = cost

    def remove_neighbor(self, neighbor_name):
        """Removes a neighbor if the link goes down."""
        if neighbor_name in self.neighbors:
            del self.neighbors[neighbor_name]

    def receive_distance_vector(self, source, dv):
        """Receives a routing table (Distance Vector) from a neighbor."""
        self.inbox.append((source, dv))

    def process_updates(self):
        """
        Processes received routing tables using the Bellman-Ford equation.
        Returns True if the routing table changed, False otherwise.
        """
        changed = False
        
        for neighbor, neighbor_dv in self.inbox:
            # If the neighbor is no longer directly connected, skip
            if neighbor not in self.neighbors:
                continue
                
            cost_to_neighbor = self.neighbors[neighbor]

            for dest, dest_cost in neighbor_dv.items():
                # Calculate the new potential cost to the destination
                new_cost = cost_to_neighbor + dest_cost if dest_cost != float('inf') else float('inf')

                # Rule 1: We discovered a brand new destination
                if dest not in self.routing_table:
                    self.routing_table[dest] = {'cost': new_cost, 'next_hop': neighbor}
                    changed = True
                    
                else:
                    current_cost = self.routing_table[dest]['cost']
                    current_next_hop = self.routing_table[dest]['next_hop']

                    # Rule 2: We found a strictly shorter path
                    if new_cost < current_cost:
                        self.routing_table[dest] = {'cost': new_cost, 'next_hop': neighbor}
                        changed = True
                        
                    # Rule 3: The neighbor we currently route through changed its cost
                    # (This is crucial for dynamic routing when links break or degrade)
                    elif current_next_hop == neighbor and new_cost != current_cost:
                        self.routing_table[dest]['cost'] = new_cost
                        changed = True

        self.inbox = [] # Clear inbox after processing
        return changed

    def get_distance_vector(self):
        """Exports the current routing costs to share with neighbors."""
        return {dest: data['cost'] for dest, data in self.routing_table.items()}


class NetworkSimulator:
    def __init__(self):
        self.routers = {}

    def add_router(self, name):
        """Adds a new router to the network."""
        self.routers[name] = Router(name)

    def add_link(self, r1, r2, cost):
        """Creates a bidirectional link between two routers."""
        self.routers[r1].update_neighbor(r2, cost)
        self.routers[r2].update_neighbor(r1, cost)

    def break_link(self, r1, r2):
        """Simulates a network cable being cut."""
        print(f"\n[ALERT] The link between {r1} and {r2} has BROKEN!")
        self.routers[r1].remove_neighbor(r2)
        self.routers[r2].remove_neighbor(r1)
        
        # Force routes that depended on this exact link to infinity so they must be recalculated
        for router_name, peer_name in [(r1, r2), (r2, r1)]:
            router = self.routers[router_name]
            for dest, info in router.routing_table.items():
                if info['next_hop'] == peer_name:
                    router.routing_table[dest]['cost'] = float('inf')

    def simulate_step(self):
        """Executes one simulation tick (exchange tables, process tables)."""
        # 1. Gather distance vectors from all routers
        dvs = {name: router.get_distance_vector() for name, router in self.routers.items()}
        
        # 2. Distribute vectors to immediate neighbors
        for name, router in self.routers.items():
            for neighbor in router.neighbors:
                router.receive_distance_vector(neighbor, dvs[neighbor])
                
        # 3. Process updates and check if anything changed
        network_changed = False
        for router in self.routers.values():
            if router.process_updates():
                network_changed = True
                
        return network_changed

    def run_until_convergence(self, max_steps=20):
        """Runs simulation ticks until no routing tables change."""
        print("Starting network convergence...")
        for step in range(1, max_steps + 1):
            changed = self.simulate_step()
            if not changed:
                print(f"✅ Network reached convergence in {step - 1} steps.\n")
                return
        print("⚠️ Warning: Network did not converge within step limit.")

    def print_routing_tables(self, specific_router=None):
        """Displays the routing tables clearly."""
        routers_to_print = [specific_router] if specific_router else self.routers.keys()
        for name in routers_to_print:
            print(f"--- Router {name} Routing Table ---")
            print(f"{'Destination':<12} | {'Cost':<6} | {'Next Hop':<10}")
            for dest, info in sorted(self.routers[name].routing_table.items()):
                cost_str = str(info['cost']) if info['cost'] != float('inf') else "INF"
                print(f"{dest:<12} | {cost_str:<6} | {info['next_hop']:<10}")
            print()


# ==========================================
# Implementation and Testing Scenario
# ==========================================
if __name__ == "__main__":
    net = NetworkSimulator()

    # 1. Create Routers
    for node in ["A", "B", "C", "D"]:
        net.add_router(node)

    # 2. Build Topology
    #   A --1-- B --1-- C
    #   |               |
    #   4               2
    #   |               |
    #   +------ D ------+
    
    net.add_link("A", "B", 1)
    net.add_link("B", "C", 1)
    net.add_link("C", "D", 2)
    net.add_link("A", "D", 4)

    print("--- Initial Network Setup ---")
    net.run_until_convergence()
    
    # Check Router A's table. It should route to C via B (Cost 2)
    net.print_routing_tables("A")

    # 3. Simulate Dynamic Event: Break a link
    # We break the fast link between B and C. 
    # Router A will now have to route to C by going the long way around through D!
    net.break_link("B", "C")
    
    # 4. Re-converge the network
    net.run_until_convergence()
    
    # Check Router A's table again. It should now route to C via D (Cost 6: A->D(4) + D->C(2))
    net.print_routing_tables("A")