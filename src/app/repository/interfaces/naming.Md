    @abstractmethod
    def create_action(self, action_record: ActionRecord, cursor: Any) -> int:
        """
        Insert a new action record and return its ID.
        """
        raise NotImplementedError

    ->during creation use ->same model name or short model name for arguments

    
    @abstractmethod
    def get_action_by_id(self, id: int, cursor: Any) -> Optional[ActionRecord]:
        """
        Get an action record by ID.
        Return None if not found.
        """
        raise NotImplementedError
    
    ->If any function require the its own table id , then use
    only id

        @abstractmethod
    def find_all_pending_discretionary_requests_by_trade_position_id_for_update(self,trade_position_id:int,cursor:Any)->List[DiscretionaryOrderRequest]:
        pass    

    ->If any other function requires the foreign key, use the name of the foriegn table with id, eg.trade_position_id


       @abstractmethod
    def update_discretionary_order_request_by_id(self,id:int,data:UpdateDiscretionaryOrderRequestDTO,cursor:Any)->None:
        pass

    ->For update request , always the pass the updatedto as data with necessary identifiers such id,etc

    ->Argument Position;
        ->First ids
        ->Data
        ->cursor

    ->Func orders:
        ->create
        ->get
        ->update
        ->delete
        ->find

    ->Get order:
        ->Base should come before derived
        such get should come before get_for_update
    ->2 space between functions